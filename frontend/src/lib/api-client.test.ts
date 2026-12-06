import { api } from './api-client';
import { ApiError } from './errors';
import { analyze } from './mocks';

function mockFetch(impl: () => Promise<Response>) {
  vi.stubGlobal('fetch', vi.fn(impl));
}
const json = (body: unknown, status = 200) =>
  Promise.resolve(new Response(JSON.stringify(body), { status }));

afterEach(() => vi.unstubAllGlobals());

describe('api client', () => {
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
