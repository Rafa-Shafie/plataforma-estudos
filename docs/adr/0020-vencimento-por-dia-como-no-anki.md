# 0020 — Vencimento por dia, como no Anki

- **Status:** Aceita (2026-12-02) · **Data:** 2026-12-02 · **Origem:** pendência registrada na ADR 0019; decisão do Rafael

## Contexto
Um card agendado para daqui a três dias vence, para o algoritmo, num instante exato (ex.: 14:00). Se o card só aparecesse a partir dessa hora, uma sessão de manhã não o mostraria, e revisar de manhã é o jeito normal de estudar.

## Decisão
- A agenda de um card diz como o vencimento vale (`por_dia`):
  - **por dia** (intervalos de um dia ou mais): o card vence a partir da **virada do dia de estudo** em que cai, a qualquer hora. Basta o vencimento cair antes do fim do dia de estudo de hoje. É o comportamento do Anki.
  - **por hora** (passos curtos de minutos, ao aprender ou ao errar): vence na hora exata.
- Quem decide qual dos dois vale é o agendador, que sabe se o card está na fase de minutos ou de dias. O domínio só obedece ao que a agenda diz.
- O dia de estudo continua virando às 03:00 (ADR 0019); o fim do dia de estudo é a próxima virada.
- A porta `RepositorioDeCards.listar_vencidos` recebe os dois instantes (`agora` e `fim_do_dia_de_estudo`), para a consulta de banco da fatia 3 ser uma só: por dia, `vence_em < fim_do_dia`; por hora, `vence_em <= agora`.

## Consequências
- Um card que vence às 18h aparece de manhã e fica disponível o dia todo; ao mesmo tempo, um card que o Rafael errou volta só depois dos minutos do passo curto.
- Revisar um card um pouco antes do horário exato é permitido e, para o algoritmo, é uma revisão adiantada de poucas horas, sem efeito prático.
- Resolve a pendência "quando um card vence" deixada na ADR 0019.
