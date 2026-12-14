// A faixa "Feedback enviado para Ana." que a tela de origem mostra ao voltar. Só em memória (o nome nunca vai ao endereço) e lida uma vez.
import { useFocusEffect } from "expo-router";
import { useCallback, useState } from "react";

let pendente: string | null = null;

export const deixarAvisoDeFeedback = (texto: string) => {
  pendente = texto;
};
export const tirarAvisoDeFeedback = (): string | null => {
  const a = pendente;
  pendente = null;
  return a;
};

/** O aviso deixado pela tela de escrever, quando esta tela volta ao foco. */
export function useAvisoDeFeedback(): string | null {
  const [aviso, setAviso] = useState<string | null>(null);
  useFocusEffect(useCallback(() => setAviso(tirarAvisoDeFeedback()), []));
  return aviso;
}
