// A porta do Sabiá na nuvem (ADR 0065): repassa o pedido ao Cloud Run, e só.
//
// Fica atrás do Cloudflare Access. Quem decide se a pessoa entra continua sendo o servidor, que
// confere o comprovante do Access. Daqui vão duas coisas a mais:
//   - X-Sabia-Endereco: o endereço público pedido;
//   - X-Serverless-Authorization: a credencial que abre o Cloud Run, que é fechado.
//
// Segredos (`wrangler secret put`): ORIGEM (o endereço do serviço no Cloud Run),
// CONTA_DE_SERVICO (o JSON da chave da conta que só pode chamar o serviço) e ENDERECO_DO_MCP.

const URL_DO_TOKEN = "https://oauth2.googleapis.com/token";
const VALIDADE_EM_SEGUNDOS = 3600;
const FOLGA_EM_SEGUNDOS = 300;

export function criarRepassador({ buscar = (...a) => fetch(...a), agora = () => Date.now() } = {}) {
  let guardada = null;

  async function credencial(env) {
    const segundos = Math.floor(agora() / 1000);
    if (guardada && guardada.origem === env.ORIGEM && segundos < guardada.renovar) {
      return guardada.token;
    }
    const conta = JSON.parse(env.CONTA_DE_SERVICO);
    const pedido = await assinar(conta, {
      iss: conta.client_email,
      sub: conta.client_email,
      aud: URL_DO_TOKEN,
      iat: segundos,
      exp: segundos + VALIDADE_EM_SEGUNDOS,
      target_audience: env.ORIGEM,
    });
    const resposta = await buscar(URL_DO_TOKEN, {
      method: "POST",
      headers: { "content-type": "application/x-www-form-urlencoded" },
      body: new URLSearchParams({
        grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer",
        assertion: pedido,
      }).toString(),
    });
    if (!resposta.ok) throw new Error(`o Google respondeu ${resposta.status} à credencial`);
    const { id_token: token } = await resposta.json();
    if (!token) throw new Error("o Google não devolveu a credencial");
    guardada = {
      origem: env.ORIGEM,
      token,
      renovar: segundos + VALIDADE_EM_SEGUNDOS - FOLGA_EM_SEGUNDOS,
    };
    return token;
  }

  return async function repassar(pedido, env) {
    const publico = new URL(pedido.url);
    if (!configurado(env)) {
      console.log("faltam segredos no Worker");
      return indisponivel();
    }
    const doMcp = publico.pathname === "/mcp" || publico.pathname.startsWith("/mcp/");
    if (publico.hostname === env.ENDERECO_DO_MCP && !doMcp) {
      return new Response("Não encontrado.", { status: 404 });
    }

    try {
      const cabecalhos = new Headers(pedido.headers);
      // O servidor só confere o comprovante assinado: a senha de máquina não segue adiante.
      for (const nome of ["host", "cf-access-client-id", "cf-access-client-secret"]) {
        cabecalhos.delete(nome);
      }
      // Sempre por cima: quem pede não escolhe nenhum dos dois.
      cabecalhos.set("x-sabia-endereco", publico.hostname);
      cabecalhos.set("x-serverless-authorization", `Bearer ${await credencial(env)}`);
      const resposta = await buscar(`${env.ORIGEM}${publico.pathname}${publico.search}`, {
        method: pedido.method,
        headers: cabecalhos,
        body: pedido.body,
        redirect: "manual",
        duplex: "half",
      });
      return comEnderecoPublico(resposta, env.ORIGEM, publico.origin);
    } catch (erro) {
      console.log(`não deu para repassar: ${erro.message}`);
      return indisponivel();
    }
  };
}

function configurado(env) {
  return Boolean(
    env.CONTA_DE_SERVICO &&
      env.ENDERECO_DO_MCP &&
      /^https:\/\/[a-z0-9.-]+\.run\.app$/.test(env.ORIGEM ?? ""),
  );
}

function indisponivel() {
  return new Response("O Sabiá não respondeu. Tente de novo em instantes.", { status: 502 });
}

// O servidor não sabe o endereço público ao montar um redirecionamento.
function comEnderecoPublico(resposta, origem, publica) {
  const destino = resposta.headers.get("location");
  if (!destino) return resposta;
  const interna = [origem, origem.replace("https:", "http:")].find((o) => destino.startsWith(`${o}/`));
  if (!interna) return resposta;
  const trocada = new Response(resposta.body, resposta);
  trocada.headers.set("location", publica + destino.slice(interna.length));
  return trocada;
}

async function assinar(conta, dados) {
  const texto = `${base64url(JSON.stringify({ alg: "RS256", typ: "JWT" }))}.${base64url(JSON.stringify(dados))}`;
  const pem = conta.private_key.replace(/-----[^-]+-----|\s/g, "");
  const chave = await crypto.subtle.importKey(
    "pkcs8",
    Uint8Array.from(atob(pem), (c) => c.charCodeAt(0)),
    { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const assinatura = await crypto.subtle.sign("RSASSA-PKCS1-v1_5", chave, new TextEncoder().encode(texto));
  return `${texto}.${base64url(new Uint8Array(assinatura))}`;
}

function base64url(dados) {
  const bytes = typeof dados === "string" ? new TextEncoder().encode(dados) : dados;
  return btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export default { fetch: criarRepassador() };
