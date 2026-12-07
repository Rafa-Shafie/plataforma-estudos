# 0027 — MCP da F1: quatro ferramentas, e o MCP nunca aprova

- **Status:** Aceita (2026-12-07) · **Data:** 2026-12-07 · **Origem:** adendo v1.2, seção 1 (ponto 1); ADR 0010 e ADR 0019

## Contexto
Na F1 o ChatGPT e o Claude entram pelo MCP. A ADR 0019 já diz que o que a IA cria nasce proposto; faltava dizer quais ferramentas existem. Sem busca, o assistente cria conceitos e cards repetidos. E o texto que ele manda pode ter erro ou uma instrução injetada por um material que leu.

## Decisão
- **Quatro ferramentas:**
  - `consultar_conceitos` (leitura): busca por nome e área, sem diferenciar acento e maiúscula; traz conceitos propostos e aprovados (nunca os descartados), com o nível e as frentes dos cards.
  - `listar_propostas` (leitura): o que espera a decisão do Rafael.
  - `registrar_despejo` (escrita): o texto do despejo e as propostas que saíram dele (ADR 0029).
  - `propor_cards` (escrita): cards para um conceito que já existe, com origem `assistente` (ADR 0036).
- **Nenhuma ferramenta aprova, edita ou descarta.** Quem aprova é o Rafael, na PWA.
- Conceito novo só entra por despejo.
- Repetir a mesma chamada não duplica: card com a mesma frente no mesmo conceito é ignorado, e a resposta avisa.
- Cada chamada tem limite de tamanho (texto e quantidade de cards), conferido no caso de uso.
- A regra mora no caso de uso; a ferramenta só traduz (ADR 0010). O esquema das ferramentas fica versionado, e um teste falha se ele mudar sem atualizar.

## Consequências
- Um erro ou uma injeção viram, no máximo, uma proposta que o Rafael descarta.
- Pedir "crie cards sobre X" quando X não existe passa por um despejo. Se incomodar no uso, vira outra ADR.
- Ferramentas das próximas fases (tentativa, simulado, dúvida) entram com ADR própria.
