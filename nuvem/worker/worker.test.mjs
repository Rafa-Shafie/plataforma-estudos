// Testes do Worker: `node --test nuvem/worker/worker.test.mjs` (o pytest também os roda).
import assert from "node:assert/strict";
import { generateKeyPairSync, verify } from "node:crypto";
import { test } from "node:test";

import { criarRepassador } from "./worker.mjs";

const ORIGEM = "https://sabia-exemplo.a.run.app";
const MCP = "mcp.exemplo.com";
const { privateKey, publicKey } = generateKeyPairSync("rsa", { modulusLength: 2048 });
const ENV = {
  ORIGEM,
  ENDERECO_DO_MCP: MCP,
  CONTA_DE_SERVICO: JSON.stringify({
    client_email: "porta@projeto-exemplo.iam.gserviceaccount.com",
    private_key: privateKey.export({ type: "pkcs8", format: "pem" }),
  }),
};

function cenario({ resposta = () => new Response("ok"), tokenOk = true } = {}) {
  const tokens = [];
  const repassados = [];
  let agora = 1_000_000_000_000;
  const buscar = async (alvo, opcoes) => {
    if (String(alvo) === "https://oauth2.googleapis.com/token") {
      tokens.push(new URLSearchParams(opcoes.body));
      return tokenOk
        ? Response.json({ id_token: `token-${tokens.length}` })
        : new Response("motivo interno do Google", { status: 400 });
    }
    repassados.push({ url: String(alvo), ...opcoes });
    return resposta();
  };
  const repassar = criarRepassador({ buscar, agora: () => agora });
  return {
    tokens,
    repassados,
    passar: (ms) => (agora += ms),
    pedir: (url, opcoes, env = ENV) => repassar(new Request(url, opcoes), env),
  };
}

test("repassa caminho, corpo e login, e põe a credencial e o endereço pedido", async () => {
  const { pedir, repassados } = cenario();

  await pedir("https://sabia.exemplo.com/api/cards?x=1", {
    method: "POST",
    body: "corpo",
    headers: { "cf-access-jwt-assertion": "comprovante", authorization: "Bearer do-app" },
  });

  const [pedido] = repassados;
  assert.equal(pedido.url, `${ORIGEM}/api/cards?x=1`);
  assert.equal(pedido.method, "POST");
  assert.equal(pedido.redirect, "manual");
  assert.equal(await new Response(pedido.body).text(), "corpo");
  assert.equal(pedido.headers.get("x-sabia-endereco"), "sabia.exemplo.com");
  assert.equal(pedido.headers.get("x-serverless-authorization"), "Bearer token-1");
  assert.equal(pedido.headers.get("cf-access-jwt-assertion"), "comprovante");
  assert.equal(pedido.headers.get("authorization"), "Bearer do-app");
});

test("quem pede não escolhe o endereço nem a credencial", async () => {
  const { pedir, repassados } = cenario();

  await pedir("https://sabia.exemplo.com/", {
    headers: { "x-sabia-endereco": "outro.exemplo.com", "x-serverless-authorization": "Bearer x" },
  });

  assert.equal(repassados[0].headers.get("x-sabia-endereco"), "sabia.exemplo.com");
  assert.equal(repassados[0].headers.get("x-serverless-authorization"), "Bearer token-1");
});

test("no endereço do MCP só passa /mcp", async () => {
  const { pedir, repassados, tokens } = cenario();

  for (const caminho of ["/", "/api/cards", "/mcpx", "/mcp/../api/cards"]) {
    assert.equal((await pedir(`https://${MCP}${caminho}`)).status, 404, caminho);
  }
  assert.equal(tokens.length, 0);
  assert.equal((await pedir(`https://${MCP}/mcp`)).status, 200);
  assert.equal(repassados.length, 1);
});

test("a credencial é assinada com a chave da conta, para o servidor certo", async () => {
  const { pedir, tokens } = cenario();

  await pedir("https://sabia.exemplo.com/");

  assert.equal(tokens[0].get("grant_type"), "urn:ietf:params:oauth:grant-type:jwt-bearer");
  const [cabecalho, corpo, assinatura] = tokens[0].get("assertion").split(".");
  const assinado = Buffer.from(`${cabecalho}.${corpo}`);
  assert.ok(verify("RSA-SHA256", assinado, publicKey, Buffer.from(assinatura, "base64url")));
  const dados = JSON.parse(Buffer.from(corpo, "base64url"));
  assert.equal(dados.iss, "porta@projeto-exemplo.iam.gserviceaccount.com");
  assert.equal(dados.aud, "https://oauth2.googleapis.com/token");
  assert.equal(dados.target_audience, ORIGEM);
  assert.equal(dados.exp - dados.iat, 3600);
});

test("guarda a credencial e pede outra antes de vencer", async () => {
  const { pedir, passar, tokens } = cenario();

  await pedir("https://sabia.exemplo.com/");
  passar(50 * 60_000);
  await pedir("https://sabia.exemplo.com/");
  assert.equal(tokens.length, 1);
  passar(6 * 60_000);
  await pedir("https://sabia.exemplo.com/");
  assert.equal(tokens.length, 2);
});

test("sem configuração completa, não repassa nada", async () => {
  const { pedir, repassados } = cenario();

  for (const falta of ["ORIGEM", "ENDERECO_DO_MCP", "CONTA_DE_SERVICO"]) {
    const resposta = await pedir("https://sabia.exemplo.com/", {}, { ...ENV, [falta]: "" });
    assert.equal(resposta.status, 502, falta);
  }
  const fora = { ...ENV, ORIGEM: "https://outro.exemplo.com" };
  assert.equal((await pedir("https://sabia.exemplo.com/", {}, fora)).status, 502);
  assert.equal(repassados.length, 0);
});

test("se o Google recusar a credencial, responde 502 sem contar o motivo", async () => {
  const { pedir, repassados } = cenario({ tokenOk: false });

  const resposta = await pedir("https://sabia.exemplo.com/");

  assert.equal(resposta.status, 502);
  assert.doesNotMatch(await resposta.text(), /Google|interno/);
  assert.equal(repassados.length, 0);
});

test("um redirecionamento do servidor volta para o endereço público", async () => {
  const resposta = () =>
    new Response(null, { status: 307, headers: { location: `${ORIGEM.replace("s:", ":")}/mcp` } });
  const { pedir } = cenario({ resposta });

  const volta = await pedir(`https://${MCP}/mcp/`);

  assert.equal(volta.status, 307);
  assert.equal(volta.headers.get("location"), `https://${MCP}/mcp`);
});

test("a senha de máquina das rotinas fica na Cloudflare", async () => {
  const { pedir, repassados } = cenario();

  await pedir("https://rotinas.exemplo.com/api/lembrete/enviar", {
    method: "POST",
    headers: { "cf-access-client-id": "id", "cf-access-client-secret": "segredo" },
  });

  assert.equal(repassados[0].headers.get("cf-access-client-id"), null);
  assert.equal(repassados[0].headers.get("cf-access-client-secret"), null);
});
