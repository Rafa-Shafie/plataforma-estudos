// A prévia do intervalo nos botões de nota (ADR 0032): o servidor diz quantos segundos cada nota
// deixaria o card sem vencer; aqui só se escreve isso do jeito que o Rafael lê.
const MINUTO = 60;
const HORA = 60 * MINUTO;
const DIA = 24 * HORA;
const MES = 30.4375 * DIA;
const ANO = 365.25 * DIA;

/** "1 min", "10 min", "5 h", "3 d", "1,5 meses", "2 anos". */
export function formatarIntervalo(segundos: number): string {
  if (segundos < MINUTO) return "<1 min";
  const minutos = Math.round(segundos / MINUTO);
  if (minutos < 60) return `${String(minutos)} min`;
  const horas = Math.round(segundos / HORA);
  if (horas < 24) return `${String(horas)} h`;
  const dias = Math.round(segundos / DIA);
  if (dias < 30) return `${String(dias)} d`;
  if (segundos < ANO) return comUnidade(segundos / MES, "mês", "meses");
  return comUnidade(segundos / ANO, "ano", "anos");
}

function comUnidade(valor: number, singular: string, plural: string): string {
  const arredondado = Math.round(valor * 10) / 10;
  const texto = String(arredondado).replace(".", ",");
  return `${texto} ${arredondado === 1 ? singular : plural}`;
}
