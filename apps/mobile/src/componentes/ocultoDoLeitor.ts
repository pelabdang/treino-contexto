import { Platform } from "react-native";

/** Esconde o desenho do leitor de tela. No react-native-svg da web `importantForAccessibility` vai parar no DOM (aviso do React); lá vale `aria-hidden`. */
export const ocultoDoLeitorSvg =
  Platform.OS === "web"
    ? ({ "aria-hidden": true } as const)
    : ({ accessible: false, importantForAccessibility: "no-hide-descendants" } as const);
