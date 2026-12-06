import type { z } from 'zod';
import { config } from './config';
import { ApiError, friendlyMessage } from './errors';
import {
  AnalysisResponseSchema,
  ApiErrorSchema,
  FamilySummarySchema,
  MetaSchema,
  SafetyPlanSchema,
  type AnalysisResponse,
  type Category,
  type FamilySummary,
  type Language,
  type Meta,
  type SafetyPlan,
  type ScamType,
  type Situation,
} from '../types/api';
import * as mocks from './mocks';

interface RequestOptions {
  signal?: AbortSignal;
  method?: 'GET' | 'POST';
  json?: unknown;
  form?: FormData;
}

/** Single place for all network calls: timeout, cancellation, validation and error mapping. */
async function request<T>(
  path: string,
  schema: z.ZodType<T>,
  { signal, method = 'GET', json, form }: RequestOptions = {},
): Promise<T> {
  const controller = new AbortController();
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, config.requestTimeoutMs);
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

export interface FamilySummaryRequest {
  summary: string;
  findings_categories: Category[];
  language: Language;
  analysis_id?: string;
}

export interface CoachRequest {
  situation: Situation;
  language?: Language;
  scam_type?: ScamType;
  region?: 'IN' | 'generic';
}

export const api = {
  meta: (signal?: AbortSignal): Promise<Meta> =>
    config.useMocks ? mocks.meta() : request('/api/v1/meta', MetaSchema, { signal }),

  analyzeText: (
    text: string,
    signal?: AbortSignal,
    language?: Language,
  ): Promise<AnalysisResponse> =>
    config.useMocks
      ? mocks.analyze('text', text)
      : request('/api/v1/analyze/text', AnalysisResponseSchema, {
          method: 'POST',
          json: { text, language },
          signal,
        }),

  analyzeUrl: (url: string, signal?: AbortSignal): Promise<AnalysisResponse> =>
    config.useMocks
      ? mocks.analyze('url', url)
      : request('/api/v1/analyze/url', AnalysisResponseSchema, {
          method: 'POST',
          json: { url },
          signal,
        }),

  analyzeEmail: (raw: string, signal?: AbortSignal): Promise<AnalysisResponse> =>
    config.useMocks
      ? mocks.analyze('email', raw)
      : request('/api/v1/analyze/email', AnalysisResponseSchema, {
          method: 'POST',
          json: { raw },
          signal,
        }),

  analyzeImage: (file: File, signal?: AbortSignal): Promise<AnalysisResponse> => {
    if (config.useMocks) return mocks.analyze('image', 'Screenshot text (mock)');
    const form = new FormData();
    form.append('file', file);
    return request('/api/v1/analyze/image', AnalysisResponseSchema, {
      method: 'POST',
      form,
      signal,
    });
  },

  coachPlan: (body: CoachRequest, signal?: AbortSignal): Promise<SafetyPlan> =>
    config.useMocks
      ? mocks.coachPlan(body.situation)
      : request('/api/v1/coach/plan', SafetyPlanSchema, { method: 'POST', json: body, signal }),

  familySummary: (body: FamilySummaryRequest, signal?: AbortSignal): Promise<FamilySummary> =>
    config.useMocks
      ? mocks.familySummary(body)
      : request('/api/v1/family/summary', FamilySummarySchema, {
          method: 'POST',
          json: body,
          signal,
        }),
};
