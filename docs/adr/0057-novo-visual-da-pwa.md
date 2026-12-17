# 0057 — Novo visual da PWA

- **Status:** Proposta · **Data:** 2026-12-17 · **Origem:** pedido do Rafael de refazer o template do front; canvas "Sabiá — novo visual", aprovado por ele em 2026-12-17

## Contexto
O front nasceu com um visual provisório (azul-petróleo, letras do sistema, sem ícone próprio). O Rafael montou um protótipo de 07/12 e pediu um template novo, com logo, que cobrisse as telas de hoje. Ele o revisou e aprovou, inclusive quatro novidades.

## Decisão
1. **Marca:** o ícone da PWA é um sabiá-laranjeira (corpo creme, peito laranja, fundo azul), em 192, 512, maskable (com margem de segurança) e apple-touch, mais o favicon e o pássaro solto do cabeçalho. O nome na tela de início continua "Estudos" (decisão de 07/12).
2. **Cores e letras:** azul `#2F5BD3` como ação, papel `#F6F5F1` de fundo, tinta `#14213D` de texto, laranja só como desenho e, em texto, `#B35400`. Inter para o texto e Space Grotesk para os títulos, **empacotadas no app** (`@fontsource-variable`), para funcionar offline. Tema escuro segue o do aparelho. Cada nota da revisão tem a sua cor e sempre o nome escrito, nunca só a cor.
3. **Navegação:** as cinco abas viram uma barra de baixo com ícones. O Manual sai das abas e vira o "?" do cabeçalho.
4. **Quatro novidades aprovadas:** o nome do conceito no card da revisão; o total de cards de cada conceito na lista; no notebook, menu lateral com quadro de atalhos e "Esperando você"; tema escuro.
5. **Fica de fora:** o visual das fases F3 a F7 (mapa, cursos, semana, projeto) e a tela de entrada. Foram desenhados só para o Rafael ver o plano. A tela de entrada espera o login próprio, quando o Sabiá for para a nuvem (ADR nova, com o Access e o MCP).
6. **Entrega em três PRs:** (1) ícone, cores, letras e navegação; (2) Revisar e notebook; (3) demais telas e a mudança na API do item 4.

## Consequências
- Duas dependências de fonte no `web/`.
- O item 4 muda a API (nome do conceito no card; total de cards no conceito): `exportar_openapi.py` e `gerar:tipos`, com teste que falhava antes.
- Nenhuma regra de negócio muda; é só apresentação.
