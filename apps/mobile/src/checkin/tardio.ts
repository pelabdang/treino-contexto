// Check-in de treino antigo (#727, PR #730): a API marca o treino fora da janela recente (`checkin_tardio`) e manda a frase pronta. O app não calcula "antigo".
import type { Atividade } from "@treino/api-client";

type ComTardio = { checkin_tardio?: boolean; checkin_tardio_texto?: string | null };

/** A linha de apoio da pergunta 1 ("Este treino foi em 12/10. Responda pelo que você lembra."), ou `null` quando o treino não é tardio. */
export function apoioTardio(a: Atividade): string | null {
  const t = a as Atividade & ComTardio;
  return t.checkin_tardio && t.checkin_tardio_texto ? t.checkin_tardio_texto : null;
}

/** `CheckinOut.tardio`: o check-in foi registrado mais de 7 dias depois do treino. */
export const registradoDepois = (c: object | null | undefined): boolean => !!(c as { tardio?: boolean } | null | undefined)?.tardio;
