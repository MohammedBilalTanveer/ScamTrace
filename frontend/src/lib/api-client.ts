import { z } from 'zod';
import { config } from './config';
import { ApiError, friendlyMessage } from './errors';
import {
  AnalysisResponseSchema,
  ApiErrorSchema,
  FamilySummarySchema,
  MetaSchema,
  SafetyPlanSchema,
  TranscriptionSchema,
  type AnalysisResponse,
  type Category,
  type FamilySummary,
  type InputLanguage,
  type Language,
  type Meta,
  type SafetyPlan,
  type ScamType,
  type Situation,
  type Transcription,
} from '../types/api';
import * as mocks from './mocks';

const HealthSchema = z.object({ status: z.string() });

/** Provider transcription timeout (30 s) plus upload and a retry; below the analysis timeout. */
const TRANSCRIBE_TIMEOUT_MS = 40_000;

interface RequestOptions {
  signal?: AbortSignal;
  method?: 'GET' | 'POST';
  json?: unknown;
  form?: FormData;
  /** Overrides the default request timeout. */
  timeoutMs?: number;
}

/** Single place for all network calls: timeout, cancellation, validation and error mapping. */
async function request<T>(
  path: string,
  schema: z.ZodType<T, z.ZodTypeDef, unknown>,
  { signal, method = 'GET', json, form, timeoutMs = config.requestTimeoutMs }: RequestOptions = {},
): Promise<T> {
  const controller = new AbortController();
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);
  const onAbort = () => controller.abort();
  signal?.addEventListener('abort', onAbort);

  try {
    const headers: Record<string, string> = { Accept: 'application/json' };
    let body: BodyInit | undefined;
    if (form) {
      body = form;
    } else if (json !== undefined) {
      headers['Content-Type'] = 'application/json';
      body = JSON.stringify(json);
    }
    const response = await fetch(`${config.apiBaseUrl}${path}`, {
      method,
      headers,
      body,
      signal: controller.signal,
      credentials: 'omit',
      referrerPolicy: 'no-referrer',
    });
    const payload: unknown = await response.json().catch(() => null);
    if (!response.ok) {
      const parsed = ApiErrorSchema.safeParse(payload);
      if (parsed.success) {
        const { code, request_id, retryable } = parsed.data.error;
        throw new ApiError(code, friendlyMessage(code), retryable, request_id ?? null);
      }
      throw new ApiError(
        'INTERNAL_ERROR',
        friendlyMessage('INTERNAL_ERROR'),
        response.status >= 500,
      );
    }
    const result = schema.safeParse(payload);
    if (!result.success) throw new ApiError('BAD_RESPONSE', friendlyMessage('BAD_RESPONSE'), true);
    return result.data;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (error instanceof DOMException && error.name === 'AbortError') {
      if (timedOut) throw new ApiError('TIMEOUT', friendlyMessage('TIMEOUT'), true);
      throw new ApiError('CANCELLED', friendlyMessage('CANCELLED'), false);
    }
    throw new ApiError('NETWORK', friendlyMessage('NETWORK'), true);
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener('abort', onAbort);
  }
}

/**
 * Language fields for every analysis endpoint (contract §8.3). Undefined values are omitted
 * from JSON bodies and multipart forms, so a v1 backend receives exactly what it did before.
 */
export interface AnalyzeLanguages {
  input_language?: InputLanguage;
  response_language?: Language;
  /** Text analysis only (contract §9.2): marks a reviewed voice transcript. Omitted when "text". */
  input_source?: 'text' | 'voice_transcript';
}

export interface FamilySummaryRequest {
  summary: string;
  findings_categories: Category[];
  language: Language;
  analysis_id?: string;
}

export interface CoachRequest {
  situation: Situation;
  response_language?: Language;
  scam_type?: ScamType;
  region?: 'IN' | 'generic';
}

/** Builds a multipart body: the file plus any language fields that are set. */
function multipart(file: File, langs: AnalyzeLanguages): FormData {
  const form = new FormData();
  form.append('file', file);
  if (langs.input_language) form.append('input_language', langs.input_language);
  if (langs.response_language) form.append('response_language', langs.response_language);
  return form;
}

const post = (json: unknown, signal?: AbortSignal): RequestOptions => ({
  method: 'POST',
  json,
  signal,
});

export const api = {
  /** Liveness only (no settings): answers as soon as the server process is up. */
  health: (signal?: AbortSignal): Promise<{ status: string }> =>
    config.useMocks
      ? Promise.resolve({ status: 'ok' })
      : request('/health/live', HealthSchema, { signal }),
  /**
   * Voice recording → transcript for the user to review (contract §9.1). Never analyses: the
   * caller sends the reviewed transcript to `analyzeText` with `input_source: 'voice_transcript'`.
   */
  transcribe: (
    audio: Blob,
    filename: string,
    inputLanguage: InputLanguage = 'auto',
    signal?: AbortSignal,
  ): Promise<Transcription> => {
    if (config.useMocks) return mocks.transcribe(inputLanguage);
    const form = new FormData();
    form.append('file', audio, filename);
    form.append('input_language', inputLanguage);
    return request('/api/v1/transcribe', TranscriptionSchema, {
      method: 'POST',
      form,
      signal,
      timeoutMs: TRANSCRIBE_TIMEOUT_MS,
    });
  },
  meta: (signal?: AbortSignal): Promise<Meta> =>
    config.useMocks ? mocks.meta() : request('/api/v1/meta', MetaSchema, { signal }),

  analyzeText: (
    text: string,
    signal?: AbortSignal,
    langs: AnalyzeLanguages = {},
  ): Promise<AnalysisResponse> =>
    config.useMocks
      ? mocks.analyze('text', text, langs)
      : request('/api/v1/analyze/text', AnalysisResponseSchema, post({ text, ...langs }, signal)),

  analyzeUrl: (
    url: string,
    signal?: AbortSignal,
    langs: AnalyzeLanguages = {},
  ): Promise<AnalysisResponse> =>
    config.useMocks
      ? mocks.analyze('url', url, langs)
      : request('/api/v1/analyze/url', AnalysisResponseSchema, post({ url, ...langs }, signal)),

  analyzeEmail: (
    raw: string,
    signal?: AbortSignal,
    langs: AnalyzeLanguages = {},
  ): Promise<AnalysisResponse> =>
    config.useMocks
      ? mocks.analyze('email', raw, langs)
      : request('/api/v1/analyze/email', AnalysisResponseSchema, post({ raw, ...langs }, signal)),

  /** Uploads a .eml/.txt file as multipart (the form normally reads it locally instead). */
  analyzeEmailFile: (
    file: File,
    signal?: AbortSignal,
    langs: AnalyzeLanguages = {},
  ): Promise<AnalysisResponse> =>
    config.useMocks
      ? mocks.analyze('email', 'Email file (mock)', langs)
      : request('/api/v1/analyze/email', AnalysisResponseSchema, {
          method: 'POST',
          form: multipart(file, langs),
          signal,
        }),

  analyzeImage: (
    file: File,
    signal?: AbortSignal,
    langs: AnalyzeLanguages = {},
  ): Promise<AnalysisResponse> =>
    config.useMocks
      ? mocks.analyze('image', 'Screenshot text (mock)', langs)
      : request('/api/v1/analyze/image', AnalysisResponseSchema, {
          method: 'POST',
          form: multipart(file, langs),
          signal,
        }),

  coachPlan: (body: CoachRequest, signal?: AbortSignal): Promise<SafetyPlan> =>
    config.useMocks
      ? mocks.coachPlan(body)
      : request('/api/v1/coach/plan', SafetyPlanSchema, post(body, signal)),

  familySummary: (body: FamilySummaryRequest, signal?: AbortSignal): Promise<FamilySummary> =>
    config.useMocks
      ? mocks.familySummary(body)
      : request('/api/v1/family/summary', FamilySummarySchema, post(body, signal)),
};
