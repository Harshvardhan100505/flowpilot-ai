import React, { useEffect, useRef, useState } from "react";
import { BookOpen, FileText, Loader2, Search, Trash2, UploadCloud } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { knowledgeApi } from "@/services/api";
import type { KnowledgeDocument, KnowledgeSearchResponse } from "@/types";
import { extractErrorMessage, formatBytes, formatDateTime } from "@/lib/utils";

export const KnowledgeBasePage: React.FC = () => {
  const fileRef = useRef<HTMLInputElement>(null);
  const [docs, setDocs] = useState<KnowledgeDocument[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [query, setQuery] = useState("Find customer refund policy");
  const [searching, setSearching] = useState(false);
  const [searchRes, setSearchRes] = useState<KnowledgeSearchResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      setDocs(await knowledgeApi.list());
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      await knowledgeApi.upload(file);
      await load();
    } catch (err) {
      setError(extractErrorMessage(err, "Upload failed."));
    } finally {
      setUploading(false);
      if (fileRef.current) fileRef.current.value = "";
    }
  };

  const handleDelete = async (id: string) => {
    try {
      await knowledgeApi.remove(id);
      setDocs((prev) => prev.filter((d) => d.id !== id));
    } catch (err) {
      setError(extractErrorMessage(err));
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setSearching(true);
    setError(null);
    try {
      setSearchRes(await knowledgeApi.search(query.trim(), 5));
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSearching(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Knowledge Base & Retrieval
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Upload PDF or TXT documents, chunk & embed them, and query via FAISS semantic similarity.
          </p>
        </div>
        <div>
          <input
            ref={fileRef}
            type="file"
            accept=".pdf,.txt,.md"
            className="hidden"
            onChange={handleUpload}
          />
          <Button
            variant="gradient"
            disabled={uploading}
            onClick={() => fileRef.current?.click()}
          >
            {uploading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <UploadCloud className="h-4 w-4" />
            )}
            Upload PDF / TXT
          </Button>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-700">
          {error}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Documents List */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BookOpen className="h-4 w-4 text-indigo-600" />
              Indexed Documents ({docs.length})
            </CardTitle>
            <CardDescription>Source files chunked and embedded for agent retrieval</CardDescription>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="flex h-36 items-center justify-center text-sm text-slate-500">
                <Loader2 className="h-4 w-4 animate-spin text-indigo-600" />
              </div>
            ) : docs.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-200 p-8 text-center text-xs text-slate-500">
                No documents uploaded yet. Upload a PDF or TXT file to build your vector index.
              </div>
            ) : (
              <div className="space-y-2.5">
                {docs.map((doc) => (
                  <div
                    key={doc.id}
                    className="flex items-center justify-between gap-3 rounded-xl border border-slate-200/80 p-3.5"
                  >
                    <div className="flex min-w-0 items-center gap-3">
                      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                        <FileText className="h-4 w-4" />
                      </div>
                      <div className="min-w-0">
                        <div className="truncate text-sm font-medium text-slate-900">
                          {doc.filename}
                        </div>
                        <div className="mt-0.5 flex flex-wrap items-center gap-2 text-[11px] text-slate-400">
                          <span>{doc.chunk_count} chunks</span>
                          <span>• {formatBytes(doc.file_size_bytes)}</span>
                          <span>• {doc.embedding_model}</span>
                          <span>• {formatDateTime(doc.created_at)}</span>
                        </div>
                      </div>
                    </div>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8 shrink-0 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      onClick={() => handleDelete(doc.id)}
                      aria-label="Delete document"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Semantic Search Tester */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Search className="h-4 w-4 text-indigo-600" />
              Semantic Retrieval Test
            </CardTitle>
            <CardDescription>Runs POST /api/knowledge/search against your vector store</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <form onSubmit={handleSearch} className="flex gap-2">
              <Input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Ask about a policy or runbook..."
              />
              <Button type="submit" variant="gradient" disabled={searching}>
                {searching ? <Loader2 className="h-4 w-4 animate-spin" /> : "Search"}
              </Button>
            </form>

            {searchRes && (
              <div className="space-y-3">
                <div className="flex flex-wrap gap-2 text-[11px]">
                  <Badge>Backend: {searchRes.vector_backend}</Badge>
                  <Badge>Model: {searchRes.embedding_model}</Badge>
                  <Badge>{searchRes.results.length} matches</Badge>
                </div>

                {searchRes.results.length === 0 ? (
                  <div className="rounded-xl bg-slate-50 p-4 text-center text-xs text-slate-500">
                    No matching chunks found.
                  </div>
                ) : (
                  <div className="space-y-2.5 max-h-[380px] overflow-y-auto pr-1">
                    {searchRes.results.map((hit) => (
                      <div
                        key={hit.chunk_id}
                        className="rounded-xl border border-slate-200/80 bg-slate-50/50 p-3.5 text-xs"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-indigo-700">
                            {hit.source_document} (chunk #{hit.chunk_index})
                          </span>
                          <Badge status="connected">
                            score: {hit.similarity_score.toFixed(3)}
                          </Badge>
                        </div>
                        <p className="mt-2 whitespace-pre-wrap leading-relaxed text-slate-700">
                          {hit.content}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};
