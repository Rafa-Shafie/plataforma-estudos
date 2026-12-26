import "@fontsource-variable/inter";
import "@fontsource-variable/space-grotesk";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { App } from "./App";
import { Entrada } from "./entrada/Entrada";
import "./estilo.css";
import { aplicarTema, temaGuardado } from "./tema";

aplicarTema(temaGuardado());

const raiz = document.getElementById("raiz");
if (raiz === null) throw new Error("Faltou o elemento #raiz no index.html.");

createRoot(raiz).render(
  <StrictMode>
    <Entrada>
      <App />
    </Entrada>
  </StrictMode>,
);
