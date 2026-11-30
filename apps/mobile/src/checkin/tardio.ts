// Check-in de treino antigo (#727, PR #730): a API marca o treino fora da janela recente (`checkin_tardio`) e manda a frase pronta. O app não calcula "antigo".
import type { Atividade } from "@treino/api-client";

/** A linha de apoio da pergunta 1 ("Este treino foi em 12/10. Responda pelo que você lembra."), ou `null` quando o treino não é tardio. */
export function apoioTardio(a: Atividade): string | null {
  return a.checkin_tardio && a.checkin_tardio_texto ? a.checkin_tardio_texto : null;
}

/** `CheckinOut.tardio`: o check-in foi registrado mais de 7 dias depois do treino. */
export const registradoDepois = (c: { tardio?: boolean } | null | undefined): boolean => !!c?.tardio;
