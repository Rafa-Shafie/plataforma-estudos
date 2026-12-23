// Os materiais de um módulo (ADR 0061): só a referência, nunca o texto.
import { useState } from "react";

import {
  type ApiDeCursos,
  type DadosDoMaterial,
  type Modulo,
  type TipoDeMaterial,
} from "../api/cliente";

const TIPOS: Record<TipoDeMaterial, string> = {
  artigo: "Artigo",
  paper: "Paper",
  video: "Vídeo",
  livro: "Livro",
  curso: "Curso",
  outro: "Outro",
};

interface Props {
  api: ApiDeCursos;
  cursoId: string;
  modulo: Modulo;
  ocupado: boolean;
  executar: (acao: () => Promise<unknown>, aoDarCerto?: () => void) => void;
}

export function Materiais({ api, cursoId, modulo, ocupado, executar }: Props) {
  // null: nenhum formulário; "novo": o de adicionar; senão, o id do que se edita.
  const [editando, setEditando] = useState<string | null>(null);
  const presentes = modulo.materiais.filter((m) => !m.removido);
  const removidos = modulo.materiais.filter((m) => m.removido);
  const fechar = () => {
    setEditando(null);
  };

  return (
    <div className="materiais">
      {presentes.length > 0 && (
        <ul>
          {presentes.map((material) => (
            <li key={material.id}>
              {editando === material.id ? (
                <FormularioDoMaterial
                  inicial={material}
                  ocupado={ocupado}
                  salvar={(dados) => {
                    executar(
                      () => api.editarMaterial(cursoId, modulo.id, material.id, dados),
                      fechar,
                    );
                  }}
                  cancelar={fechar}
                />
              ) : (
                <div className="linha-de-modulo">
                  <span>
                    {material.endereco === null ? (
                      material.titulo
                    ) : (
                      <a href={material.endereco} target="_blank" rel="noreferrer">
                        {material.titulo}
                      </a>
                    )}{" "}
                    <small>{TIPOS[material.tipo]}</small>
                  </span>
                  <div>
                    <button
                      type="button"
                      aria-label={`Editar ${material.titulo}`}
                      onClick={() => {
                        setEditando(material.id);
                      }}
                    >
                      Editar
                    </button>
                    <button
                      type="button"
                      aria-label={`Remover ${material.titulo}`}
                      disabled={ocupado}
                      onClick={() => {
                        executar(() => api.removerMaterial(cursoId, modulo.id, material.id));
                      }}
                    >
                      Remover
                    </button>
                  </div>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
      {editando === "novo" ? (
        <FormularioDoMaterial
          ocupado={ocupado}
          salvar={(dados) => {
            executar(() => api.adicionarMaterial(cursoId, modulo.id, dados), fechar);
          }}
          cancelar={fechar}
        />
      ) : (
        <button
          type="button"
          className="adicionar-material"
          aria-label={`Adicionar material em ${modulo.nome}`}
          onClick={() => {
            setEditando("novo");
          }}
        >
          + Material
        </button>
      )}
      {removidos.length > 0 && (
        <details className="descartados">
          <summary>Materiais removidos ({removidos.length})</summary>
          <ul>
            {removidos.map((material) => (
              <li key={material.id}>
                <span>{material.titulo}</span>
                <button
                  type="button"
                  aria-label={`Restaurar ${material.titulo}`}
                  disabled={ocupado}
                  onClick={() => {
                    executar(() => api.restaurarMaterial(cursoId, modulo.id, material.id));
                  }}
                >
                  Restaurar
                </button>
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

interface PropsDoFormulario {
  inicial?: DadosDoMaterial;
  ocupado: boolean;
  salvar: (dados: DadosDoMaterial) => void;
  cancelar: () => void;
}

function FormularioDoMaterial({ inicial, ocupado, salvar, cancelar }: PropsDoFormulario) {
  const [titulo, setTitulo] = useState(inicial?.titulo ?? "");
  const [tipo, setTipo] = useState<TipoDeMaterial>(inicial?.tipo ?? "artigo");
  const [endereco, setEndereco] = useState(inicial?.endereco ?? "");

  return (
    <form
      className="formulario"
      onSubmit={(e) => {
        e.preventDefault();
        salvar({ titulo, tipo, endereco: endereco.trim() === "" ? null : endereco });
      }}
    >
      <label>
        Título
        <input
          value={titulo}
          maxLength={200}
          onChange={(e) => {
            setTitulo(e.target.value);
          }}
        />
      </label>
      <label>
        Tipo
        <select
          value={tipo}
          onChange={(e) => {
            setTipo(e.target.value as TipoDeMaterial);
          }}
        >
          {Object.entries(TIPOS).map(([valor, rotulo]) => (
            <option key={valor} value={valor}>
              {rotulo}
            </option>
          ))}
        </select>
      </label>
      <label>
        Endereço (opcional)
        <input
          type="url"
          value={endereco}
          maxLength={500}
          placeholder="https://"
          onChange={(e) => {
            setEndereco(e.target.value);
          }}
        />
      </label>
      <div className="acoes">
        <button type="submit" disabled={ocupado || titulo.trim() === ""}>
          Salvar
        </button>
        <button type="button" onClick={cancelar}>
          Cancelar
        </button>
      </div>
    </form>
  );
}
