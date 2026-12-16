import {afterEach, describe, expect, it, vi} from 'vitest';
import {getHealth, runCommand} from '@/lib/api';

afterEach(() => vi.restoreAllMocks());

describe('cliente da API', () => {
  it('retorna null quando a API está offline', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('offline'));
    expect(await getHealth()).toBeNull();
  });

  it('envia o comando como JSON e propaga erros HTTP', async () => {
    const spy = vi.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', {status: 500}));
    await expect(runCommand('teste')).rejects.toThrow('API 500');
    expect(JSON.parse(spy.mock.calls[0][1]!.body as string)).toEqual({request: 'teste'});
  });
});
