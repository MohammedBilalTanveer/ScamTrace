import { api } from './api-client';
import { ApiError } from './errors';
import { analyze } from './mocks';
import backendMeta from '../test/fixtures/meta.backend.json';

function mockFetch(impl: () => Promise<Response>) {
  vi.stubGlobal('fetch', vi.fn(impl));
}
const json = (body: unknown, status = 200) =>
  Promise.resolve(new Response(JSON.stringify(body), { status }));

afterEach(() => vi.unstubAllGlobals());

describe('api client', () => {
  // Regression: `features.llm_provider` is a string, and the old schema (booleans only) rejected
  // every real /meta response, so the page always claimed the service was unreachable.
  it('parses a real /meta response captured from the backend', async () => {
    mockFetch(() => json(backendMeta));
    const meta = await api.meta();
    expect(meta.features.llm_provider).toBe('none');
    expect(meta.features.email_file).toBe(true);
  });

  it('parses /meta with a named AI provider', async () => {
    mockFetch(() =>
      json({
        ...backendMeta,
        features: { ...backendMeta.features, llm: true, llm_provider: 'gemini' },
      }),
    );
    expect((await api.meta()).features.llm_provider).toBe('gemini');
  });

  it('parses a valid analysis response', async () => {
    const fixture = await analyze('text', 'Pay a refundable registration fee of 499 now');
    mockFetch(() => json(fixture));
    const result = await api.analyzeText('hello');
    expect(result.analysis_id).toBe(fixture.analysis_id);
    const call = (fetch as unknown as ReturnType<typeof vi.fn>).mock.calls[0]!;
    expect(call[1].credentials).toBe('omit');
    expect(call[0]).toMatch(/\/api\/v1\/analyze\/text$/);
  });

  it('maps the error envelope to a friendly ApiError', async () => {
    mockFetch(() =>
      json(
        {
          error: {
            code: 'RATE_LIMITED',
            message: 'internal',
            request_id: 'req_1',
            retryable: true,
          },
        },
        429,
      ),
    );
    const err = await api.analyzeText('x').catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).code).toBe('RATE_LIMITED');
    expect((err as ApiError).message).toMatch(/wait/i);
    expect((err as ApiError).requestId).toBe('req_1');
  });

  it('rejects schema-invalid responses', async () => {
    mockFetch(() => json({ nonsense: true }));
    await expect(api.analyzeText('x')).rejects.toMatchObject({ code: 'BAD_RESPONSE' });
  });

  it('maps network failures and cancellation', async () => {
    mockFetch(() => Promise.reject(new TypeError('offline')));
    await expect(api.analyzeText('x')).rejects.toMatchObject({ code: 'NETWORK' });

    vi.stubGlobal(
      'fetch',
      vi.fn(
        (_u: string, init: RequestInit) =>
          new Promise((_res, rej) => {
            init.signal?.addEventListener('abort', () => rej(new DOMException('a', 'AbortError')));
          }),
      ),
    );
    const ctl = new AbortController();
    const p = api.analyzeText('x', ctl.signal);
    ctl.abort();
    await expect(p).rejects.toMatchObject({ code: 'CANCELLED' });
  });
});

describe('api client: v1.1 language fields', () => {
  const calls = () =>
    (fetch as unknown as ReturnType<typeof vi.fn>).mock.calls as [string, RequestInit][];

  it('sends input_language and response_language in JSON bodies', async () => {
    const fixture = await analyze('text', 'Pay a fee now');
    mockFetch(() => json(fixture));
    await api.analyzeText('hello', undefined, { input_language: 'hi', response_language: 'kn' });
    await api.analyzeUrl('https://example.test', undefined, { response_language: 'hi' });
    const textBody = JSON.parse(String(calls()[0]![1].body)) as Record<string, unknown>;
    expect(textBody).toEqual({ text: 'hello', input_language: 'hi', response_language: 'kn' });
    const urlBody = JSON.parse(String(calls()[1]![1].body)) as Record<string, unknown>;
    expect(urlBody).toEqual({ url: 'https://example.test', response_language: 'hi' });
    for (const [, init] of calls()) expect(String(init.body)).not.toMatch(/ui_?lang|locale/i);
  });

  it('appends the language fields to multipart forms (image and email file)', async () => {
    const fixture = await analyze('image', 'x');
    mockFetch(() => json(fixture));
    const file = new File(['abc'], 'shot.png', { type: 'image/png' });
    await api.analyzeImage(file, undefined, { input_language: 'auto', response_language: 'hi' });
    await api.analyzeEmailFile(new File(['raw'], 'm.eml'), undefined, { response_language: 'kn' });
    const img = calls()[0]![1].body as FormData;
    expect(img).toBeInstanceOf(FormData);
    expect(img.get('input_language')).toBe('auto');
    expect(img.get('response_language')).toBe('hi');
    expect(img.get('file')).toBeInstanceOf(File);
    const eml = calls()[1]![1].body as FormData;
    expect(eml.get('response_language')).toBe('kn');
    expect(eml.has('input_language')).toBe(false);
  });

  it('still parses a v1 analysis response with no language block, using safe defaults', async () => {
    const fixture = await analyze('text', 'Pay a fee now');
    const v1: Record<string, unknown> = { ...fixture };
    delete v1.language;
    mockFetch(() => json(v1));
    const result = await api.analyzeText('hello');
    expect(result.language).toMatchObject({ detected: 'unknown', translation_status: 'reviewed' });
  });

  it('still parses a v1 meta response without the v1.1 language fields', async () => {
    mockFetch(() =>
      json({
        version: '1.0.0',
        mode: 'degraded_demo',
        input_modes: ['text', 'url'],
        limits: {
          max_text_chars: 10000,
          max_upload_bytes: 5242880,
          max_url_chars: 2048,
          image_types: ['image/png'],
        },
        features: { ai: false },
        languages: ['en'],
        rules_version: 'r1',
        privacy: { stores_content: false, notice: 'Not stored.' },
      }),
    );
    const meta = await api.meta();
    expect(meta.language_details).toEqual([]);
    expect(meta.input_language_detection).toBe(false);
    expect(meta.privacy.provider_disclosure).toBeNull();
  });
});
