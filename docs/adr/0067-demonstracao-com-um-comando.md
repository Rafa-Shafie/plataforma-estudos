# 0067 — Demonstração: testar o Sabiá na própria máquina com um comando

- **Status:** Aceita (2026-12-28) · **Data:** 2026-12-28 · **Origem:** pedido do Rafael em 2026-12-28; convive com a ADR 0001 (usuário único), a ADR 0023 (pedido local sem login) e a ADR 0028

## Contexto
O repositório é público, mas o app no ar só abre para o Rafael. Quem clona para avaliar o projeto precisa do uv, do Node 24 e do Docker, roda vários comandos e encontra o app vazio: não chega a ver uma revisão.

O servidor só dispensa login para pedido local (`127.0.0.1`, sem proxy). Dentro de um contêiner, o pedido do navegador chega de outro endereço e é recusado.

## Decisão

1. **Um comando, só com o Docker instalado**, e depois abrir `http://127.0.0.1:8000`:
   ```
   docker compose -f demonstracao.yml up --build
   ```
2. **O login não muda, e não passa a existir nada que o desligue.** No contêiner da demonstração o servidor sobe como no notebook, ouvindo só em `127.0.0.1`, e um repassador de poucas linhas, que só existe na demonstração, leva até ele o que chega pela porta publicada.
3. **A porta é publicada só no próprio computador** (`127.0.0.1`).
4. **Banco separado e descartável:** projeto do Compose com nome próprio (`sabia-demonstracao`), sem porta publicada e sem volume. Desligou, sumiu. O banco de desenvolvimento não é tocado.
5. **Dados inventados**, criados por um script que usa os mesmos casos de uso do app (sem SQL direto), com o relógio no passado para haver histórico:
   - áreas de tecnologia e, num espaço à parte, inglês;
   - cards dos três tipos, alguns vencendo hoje;
   - propostas esperando aprovação;
   - um curso, itens na fila de aprendizado, uma dúvida e erros de lista.

   Os textos são escritos para a demonstração; nada vem do banco do Rafael. O script se recusa a escrever num banco que já tenha dados.
6. **A produção não muda:** a demonstração tem receita própria, e o repassador e os exemplos não entram na imagem de produção.
7. **Para não apodrecer:** um teste de integração roda o script dos exemplos contra o Postgres, e um job novo no GitHub monta a demonstração e confere que há card para revisar. **Aceitar esta ADR autoriza esse job em `.github/workflows/`.**
8. **README:** uma seção "Experimente" no alto, com o comando e algumas telas tiradas da própria demonstração.

## Consequências
- Quem avalia precisa do Docker, e a primeira vez leva alguns minutos para montar.
- Quem alterar o arquivo para publicar a porta na rede abre o app sem login para aquela rede. Lá só há dados inventados.
- O lembrete no iPhone não funciona na demonstração: ele pede um endereço público.
- Mudança num caso de uso pode quebrar o script dos exemplos; o teste acusa.
- O CI ganha um job e fica mais demorado.

## Alternativas descartadas
- **Uma variável que desliga o login:** mais simples, mas um erro de configuração abriria o app de verdade.
- **Demonstração pública hospedada:** ninguém instalaria nada, mas pede hospedagem, proteção contra abuso e limpeza dos dados, num app de usuário único.
- **GitHub Codespaces:** roda no navegador, mas o pedido passa por um proxy do GitHub, e o servidor não trata pedido de proxy como local.
- **Só fotos:** mostram a aparência, não o funcionamento.
