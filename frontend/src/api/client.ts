import axios from "axios";

const client = axios.create({
  baseURL: "http://127.0.0.1:8000/api",
  timeout: 60000,
});

export interface Literature {
  id: number;
  title: string;
  authors?: string;
  year?: number;
  doi?: string;
  arxiv_id?: string;
  abstract?: string;
  journal?: string;
  source?: string;
  file_path?: string;
  created_at?: string;
}

export interface Conversation {
  id: number;
  literature_id?: number;
  title: string;
  created_at?: string;
}

export interface Message {
  id: number;
  conversation_id: number;
  role: string;
  content: string;
  sources_json?: string;
  created_at?: string;
}

export interface RagResponse {
  answer: string;
  sources: any[];
  conversation_id: number;
}

export const literatureApi = {
  list: (page = 1) => client.get<Literature[]>(`/literature/?page=${page}`).then((r) => r.data),
  get: (id: number) => client.get<Literature>(`/literature/${id}`).then((r) => r.data),
  upload: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return client.post<Literature>("/literature/upload", form).then((r) => r.data);
  },
  delete: (id: number) => client.delete(`/literature/${id}`),
};

export const ragApi = {
  createConversation: (data: { literature_id?: number; title?: string }) =>
    client.post<Conversation>("/rag/conversations", data).then((r) => r.data),
  listConversations: () =>
    client.get<Conversation[]>("/rag/conversations").then((r) => r.data),
  getMessages: (convId: number) =>
    client.get<Message[]>(`/rag/conversations/${convId}/messages`).then((r) => r.data),
  query: (data: { conversation_id: number; question: string; literature_ids?: number[] }) =>
    client.post<RagResponse>("/rag/query", data).then((r) => r.data),
};

export interface SearchPaper {
  title: string;
  authors: string[];
  year?: number;
  doi?: string;
  arxiv_id?: string;
  abstract?: string;
  journal?: string;
  source: string;
  citation_count: number;
  open_access_url?: string;
  tldr?: string;
  imported: boolean;
}

export interface SearchResult {
  query: string;
  search_query: string;
  total: number;
  results: SearchPaper[];
}

export const searchApi = {
  search: (q: string, discipline = "all") =>
    client.get<SearchResult>("/search/", { params: { q, discipline } }).then((r) => r.data),
  importPaper: (paper: SearchPaper) =>
    client.post<{ id: number; title: string }>("/search/import", paper).then((r) => r.data),
};

export default client;
