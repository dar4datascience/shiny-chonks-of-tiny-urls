import data from "../redirects.json";
import { buildTable, handleRequest, type Redirect } from "./redirects";

const table = buildTable(data as Redirect[]);

export default {
  fetch: (request) => handleRequest(request, table),
} satisfies ExportedHandler;
