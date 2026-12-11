# Saúde: do iPhone ao Dot

Contrato proposto em 11/12/2026. **Nada aqui está construído nem testado no seu iPhone.** A saúde fica fora do Sabiá: outro destino, outro banco, nenhum card ([ADR 0044](../adr/0044-o-sabia-no-ecossistema.md)).

```
apps → Apple Saúde → Atalhos → pasta privada → Dot (só leitura)
```

## Primeiro teste

Antes de montar tudo, descubra se o caminho simples funciona. No app Atalhos:

1. Ação **Texto** com `teste`.
2. Ação **Salvar Arquivo**, com "Perguntar Onde Salvar" desligado, numa pasta privada `Saude` do Google Drive.
3. Rode, e rode de novo.

Três resultados possíveis:

- **Salvou no Drive sem perguntar:** seguimos pela versão 1.
- **Só deixa escolher iCloud ou "No Meu iPhone":** há relatos disso ([fórum da Apple](https://discussions.apple.com/thread/256042925)). O Dot não lê esses lugares; seguimos pela versão 2.
- **Criou dois arquivos com o mesmo nome:** tudo bem, a regra de leitura abaixo trata.

Depois confirme que o Dot consegue ler o arquivo da pasta. Sem isso, a versão 1 não serve.

## Destino

- **Versão 1:** pasta `Saude` no seu Drive, sem link público e sem compartilhamento. Nenhum código.
- **Versão 2, se a 1 falhar:** um receptor mínimo em Google Apps Script que grava na mesma pasta. O Atalho envia o JSON por HTTPS ("Obter Conteúdo de URL"), com um token longo no corpo, um por aparelho, que você pode trocar. Ele só grava, não devolve dados e não registra o conteúdo. Não depende do notebook ligado. **É um endereço exposto na internet: só monto com o seu ok.**

## Formato `saude.v1`

Um arquivo por data local, `saude-AAAA-MM-DD.json`. O esquema é [saude.v1.schema.json](exemplos/saude.v1.schema.json).

| Campo | O que é |
|---|---|
| `formato` | `saude.v1` |
| `data`, `fuso` | o dia a que os dados se referem |
| `exportado_em` | quando o Atalho rodou |
| `dispositivo` | de onde saiu |
| `medidas[]` | uma por tipo |
| `medidas[].estado` | `ok`, `sem_registro` ou `erro` |
| `medidas[].valor` | só quando `ok` |
| `medidas[].origem` | o app que registrou; só uma por tipo |
| `medidas[].inicio`, `fim` | quando é um intervalo (sono, treino) |

| Tipo | Unidade | Origem preferida |
|---|---|---|
| `passos` | `contagem` | uma só, a que você validar (StepsApp ou Mi Fitness) |
| `sono` | `min` | Mi Fitness |
| `cardio_duracao`, `cardio_distancia` | `min`, `km` | Mi Fitness |
| `energia_ativa` | `kcal` | Mi Fitness |
| `fc_repouso` | `bpm` | Mi Fitness |
| `treino_forca` | `min` | Rivlo, se ele gravar no Saúde (não confirmado) |
| `energia_ingerida`, `proteina`, `carboidrato`, `gordura`, `fibra` | `kcal`, `g` | Foodvisor |
| `peso`, `gordura_corporal` | `kg`, `%` | Foodvisor |
| `agua` | `ml` | o que já registrar no Saúde |

Micronutrientes vão em `micronutrientes[]` (`nome`, `valor`, `unidade`) e são consolidados uma vez por mês.

## Regras

1. **Ausência não é zero.** Sem dado, `sem_registro`; falha de leitura ou de permissão, `erro`. Nenhum dos dois leva `valor`.
2. **Foto, não soma.** Cada exportação substitui o dia. Havendo dois arquivos da mesma data, vale o de `exportado_em` mais recente.
3. **Hoje e ontem.** Toda execução reexporta os dois, para pegar sincronização atrasada e correções.
4. **Sono** conta no dia em que você acordou: janela das 18h da véspera às 18h do dia, só os estágios dormindo, de uma origem.
5. **Uma origem por tipo.** Nunca some pulseira e iPhone.
6. **Alimentação** é o que foi registrado, nunca meta ou estimativa.
7. **Água perguntada pelo Dot** fica no registro de rotina dele, como "declarada", e não no arquivo (que é sobrescrito). Se o arquivo já tiver água, ele não pergunta.

## O Atalho

Um só, reutilizado pelos gatilhos. Para cada uma das duas datas: **Buscar Amostras de Saúde** por tipo (filtrando origem e janela) → montar um **Dicionário** → **Salvar Arquivo** (ou enviar, na versão 2).

O iOS pode negar a leitura do Saúde com o iPhone **bloqueado** ([fórum de desenvolvedores](https://developer.apple.com/forums/thread/824819)). Por isso, prefira gatilhos que acontecem com ele em uso: "alarme parado" de manhã, "ao abrir um app" à noite, e um botão manual. Os horários que você sugeriu (07h45, 21h15, domingo 17h45) valem como meta. O Dot mostra sempre o `exportado_em` da última captura.

Comece só com **passos e sono** por três dias, comparando com o que o app Saúde mostra. Depois acrescente os outros tipos.

## Validação com dados inventados

Antes de usar dados seus, ponha os três arquivos de [`exemplos/`](exemplos/) na pasta e peça ao Dot: "resuma os dias 05 e 06/01/2026". A resposta certa:

| Pergunta | Esperado |
|---|---|
| Sono de 05/01 | 7h12, de 23h38 do dia 4 às 7h02 do dia 5 |
| Passos de 06/01 | 9.120 (a exportação mais recente), **não** 15.250 |
| Peso de 06/01 | sem registro, **não** 0 |
| Alimentação de 06/01 | falha de leitura, **não** "não comeu" |
| Água de 05/01 | 1.800 ml, sem perguntar de novo |

Se errar alguma, não ligamos a rotina de saúde até corrigir.

A autenticação e as falhas de envio só existem na versão 2, e serão testadas quando ela for construída.
