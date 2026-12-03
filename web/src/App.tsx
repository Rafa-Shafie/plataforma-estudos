import { criarApi } from "./api/cliente";
import { Revisao } from "./revisao/Revisao";

const api = criarApi();

export function App() {
  return <Revisao api={api} />;
}
