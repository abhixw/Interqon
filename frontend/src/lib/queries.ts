import { useMutation, useQuery, useQueryClient, type QueryClient } from "@tanstack/react-query";
import { api, qs } from "./api";
import type {
  Bookmarks,
  Collection,
  CollectionDetail,
  Dashboard,
  GeneratedQuestion,
  ResumeDetail,
  ResumeSummary,
  Run,
  SearchResult,
  Status,
  SubjectDetail,
  SubjectSummary,
  TopicDetail,
} from "./types";

/** Refresh every cached view of user data (cheap: only mounted queries refetch). */
export function refreshUserData(qc: QueryClient) {
  return qc.invalidateQueries({ predicate: (q) => q.queryKey[0] !== "me" });
}

// ---------- study ----------

export const useDashboard = () => useQuery({ queryKey: ["dashboard"], queryFn: () => api.get<Dashboard>("/dashboard") });
export const useSubjects = () => useQuery({ queryKey: ["subjects"], queryFn: () => api.get<SubjectSummary[]>("/subjects") });
export const useSubject = (slug: string) =>
  useQuery({ queryKey: ["subject", slug], queryFn: () => api.get<SubjectDetail>(`/subjects/${slug}`) });
export const useTopic = (subject: string, topic: string) =>
  useQuery({ queryKey: ["topic", subject, topic], queryFn: () => api.get<TopicDetail>(`/subjects/${subject}/topics/${topic}`) });

export function useSetTopicStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ topicId, status }: { topicId: number; status: Status }) =>
      api.put(`/progress/topics/${topicId}`, { status }),
    onSettled: () => refreshUserData(qc),
  });
}

export type BookmarkKind = "topics" | "questions" | "generated";

export function useToggleBookmark() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ kind, id, on }: { kind: BookmarkKind; id: string | number; on: boolean }) =>
      on ? api.post(`/bookmarks/${kind}/${id}`) : api.delete(`/bookmarks/${kind}/${id}`),
    onSettled: () => refreshUserData(qc),
  });
}

export const useBookmarks = () => useQuery({ queryKey: ["bookmarks"], queryFn: () => api.get<Bookmarks>("/bookmarks") });

// ---------- resumes ----------

export const useResumes = () => useQuery({ queryKey: ["resumes"], queryFn: () => api.get<ResumeSummary[]>("/resumes") });
export const useResume = (id: string) =>
  useQuery({ queryKey: ["resume", id], queryFn: () => api.get<ResumeDetail>(`/resumes/${id}`) });

export function useUploadResume() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (file: File) => {
      const fd = new FormData();
      fd.append("file", file);
      return api.post<ResumeDetail>("/resumes", fd);
    },
    onSuccess: () => refreshUserData(qc),
  });
}

export function useDeleteResume() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api.delete(`/resumes/${id}`),
    onSuccess: () => refreshUserData(qc),
  });
}

export function useAnalyzeResume(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api.post<ResumeDetail>(`/resumes/${id}/analyze`),
    onSuccess: () => refreshUserData(qc),
  });
}

export interface GenerateParams {
  categories: string[];
  difficulties: string[];
  count: number;
  focus: string;
}

export function useGenerate(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: GenerateParams) =>
      api.post<{ run: Run; questions: GeneratedQuestion[] }>(`/resumes/${id}/generate`, { ...body }),
    onSuccess: () => refreshUserData(qc),
  });
}

export interface QuestionFilters {
  run_id?: string;
  category?: string;
  difficulty?: string;
  grounding?: string;
  completed?: string;
  bookmarked?: string;
  resume_id?: string;
  q?: string;
}

export const useResumeQuestions = (id: string, f: QuestionFilters) =>
  useQuery({
    queryKey: ["resumeQuestions", id, f],
    queryFn: () => api.get<GeneratedQuestion[]>(`/resumes/${id}/questions${qs({ ...f })}`),
  });

export const useGenerated = (f: QuestionFilters) =>
  useQuery({ queryKey: ["generated", f], queryFn: () => api.get<GeneratedQuestion[]>(`/generated${qs({ ...f })}`) });

export function useSetGeneratedCompleted() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, completed }: { id: string; completed: boolean }) =>
      api.patch<GeneratedQuestion>(`/generated/${id}`, { completed }),
    onSettled: () => refreshUserData(qc),
  });
}

export function useAnswerFollowUps() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, answer }: { id: string; answer: string }) =>
      api.post<GeneratedQuestion>(`/generated/${id}/follow-ups`, { answer }),
    onSuccess: () => refreshUserData(qc),
  });
}

// ---------- collections ----------

export const useCollections = () => useQuery({ queryKey: ["collections"], queryFn: () => api.get<Collection[]>("/collections") });
export const useCollection = (id: string) =>
  useQuery({ queryKey: ["collection", id], queryFn: () => api.get<CollectionDetail>(`/collections/${id}`) });

export function useCreateCollection() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { name: string; description?: string }) => api.post<Collection>("/collections", body),
    onSuccess: () => refreshUserData(qc),
  });
}

export function useUpdateCollection(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { name?: string; description?: string }) => api.patch<Collection>(`/collections/${id}`, body),
    onSuccess: () => refreshUserData(qc),
  });
}

export function useDeleteCollection() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api.delete(`/collections/${id}`),
    onSuccess: () => refreshUserData(qc),
  });
}

export function useCollectionItem() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ collectionId, questionId, on }: { collectionId: string; questionId: string; on: boolean }) =>
      on
        ? api.post<Collection>(`/collections/${collectionId}/items/${questionId}`)
        : api.delete<Collection>(`/collections/${collectionId}/items/${questionId}`),
    onSettled: () => refreshUserData(qc),
  });
}

// ---------- search ----------

export const useSearch = (params: Record<string, string>) =>
  useQuery({
    queryKey: ["search", params],
    queryFn: () => api.get<SearchResult>(`/search${qs(params)}`),
    enabled: Object.values(params).some((v) => v && v !== "all"),
    placeholderData: (prev) => prev,
  });
