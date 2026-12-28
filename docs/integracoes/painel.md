# Painel: dias com revisão

Para o Rafael e para quem programar o Painel. Segue a [ADR 0066](../adr/0066-contagem-por-dia-para-o-painel.md), **ainda proposta**: nada disto existe no servidor.

## No Cloudflare (só o Rafael)
O *Client Secret* é senha: vai direto do Cloudflare para o cofre do Painel, sem passar por chat, arquivo ou print.

### 1. Criar o token do Painel
1. **Zero Trust → Access controls → Service credentials → Service Tokens → Create Service Token**.
2. Nome: `painel-sabia`.
3. **Service Token Duration:** mais de um ano (o padrão vence no fim de 2027).
4. **Generate token**. O *Client ID* e o *Client Secret* aparecem, e o segredo **só desta vez**. Deixe a aba aberta até o passo 2.

### 2. Guardar no cofre do Painel
Em outra aba: **Workers & Pages → painel → Settings → Variables and Secrets → Add**, tipo **Secret**. Crie dois:

| Nome | Valor |
|---|---|
| `SABIA_ACCESS_ID` | o *Client ID* |
| `SABIA_ACCESS_SECRET` | o *Client Secret* |

Salve e publique (*Deploy*). Se perder o segredo, gere outro token.

### 3. Criar a aplicação que guarda o caminho
1. **Zero Trust → Access controls → Applications → Create new application → Self-hosted and private**.
2. Nome: `Sabia - Painel`.
3. **Add public hostname:** subdomínio `estudos`, domínio `rafashafie.site`, caminho `api/integracoes/painel/dias`.
4. Em políticas, crie uma: nome `painel`, ação **Service Auth**, *Include* → **Service Token** → `painel-sabia`. Nenhuma outra política, em especial nenhuma *Allow* com seu e-mail.
5. Salve.

Não edite as aplicações da PWA nem do MCP.

### 4. Pegar o AUD
Abra a aplicação criada → **Additional settings** → o campo **AUD Tag** (pode aparecer como *Token*). Não é senha, mas não vai para o repositório. Ele entra na configuração do servidor como `ESTUDOS_ACCESS_PAINEL_AUD`.

## No Painel (programação)
- Ligar a opção `global_fetch_strictly_public` no `compatibility_flags` do Worker. Ela muda todos os `fetch` dele: teste os outros.
- Chamar `https://estudos.rafashafie.site/api/integracoes/painel/dias?de=…&ate=…` com os cabeçalhos `CF-Access-Client-Id` e `CF-Access-Client-Secret`, e `redirect: "manual"`.
- Qualquer resposta diferente de 200 é "não sei", **nunca zero**.
- Reler os últimos 7 dias a cada vez: uma resposta desfeita muda a contagem.
- No máximo 62 dias por pedido.
- Não registrar os cabeçalhos em log.
