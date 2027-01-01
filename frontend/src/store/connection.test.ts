import { beforeEach, afterEach, it, expect, vi } from 'vitest';
import { useBriefStore as store } from './useBriefStore';
import { CONNECTION_ERROR } from '../services/api';

const ok = () => Response.json({status: 'ok', rules_ready: true});
const down = () => new Response('Bad gateway', {status: 502});
beforeEach(() => {
  vi.useFakeTimers();
  store.getState().resetSession();
  store.setState({health:null,healthError:null,connecting:false});
});
afterEach(() => {vi.useRealTimers();vi.unstubAllGlobals();});

it('shares one startup check and rejects a wake page and unready JSON', async () => {
  const fetch = vi.fn().mockResolvedValueOnce(new Response('<html>starting</html>'))
    .mockResolvedValueOnce(Response.json({status:'ok',rules_ready:false})).mockResolvedValueOnce(ok());
  vi.stubGlobal('fetch',fetch);
  const checks = [store.getState().checkBackendHealth(), store.getState().checkBackendHealth()];
  expect(store.getState().connecting).toBe(true);
  await vi.runAllTimersAsync();
  await Promise.all(checks);
  expect(fetch).toHaveBeenCalledTimes(3);
  expect(store.getState().health?.rules_ready).toBe(true);
  expect(store.getState().connecting).toBe(false);
});

it('stops retrying and allows a manual reconnect without losing input',async()=>{
  const fetch=vi.fn(async()=>down());
  vi.stubGlobal('fetch',fetch);
  store.getState().setOriginalText('My unsent draft');
  const check=store.getState().checkBackendHealth();
  await vi.advanceTimersByTimeAsync(90001);
  await check;
  expect(store.getState().healthError).toBe(CONNECTION_ERROR);
  expect(fetch.mock.calls.length).toBeLessThan(18);
  fetch.mockResolvedValueOnce(ok());
  await store.getState().checkBackendHealth();
  expect(store.getState().healthError).toBeNull();
  expect(store.getState().originalText).toBe('My unsent draft');
});

it('never retries a validation failure', async()=>{
  const fetch=vi.fn(async()=>new Response('{}',{status:422}));
  vi.stubGlobal('fetch',fetch);
  store.getState().setOriginalText('Brief');
  await store.getState().analyzeRequest();
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(store.getState().error).toContain('422');
});

it('cancels a pending retry after the original request changes', async()=>{
  const fetch=vi.fn().mockResolvedValueOnce(down()).mockResolvedValueOnce(down()).mockResolvedValueOnce(ok());
  vi.stubGlobal('fetch',fetch);
  store.getState().setOriginalText('Old request');
  const analysis=store.getState().analyzeRequest();
  await vi.advanceTimersByTimeAsync(100);
  store.getState().setOriginalText('Changed request');
  await vi.runAllTimersAsync();
  await analysis;
  expect(fetch.mock.calls.filter(([url])=>url.endsWith('/review'))).toHaveLength(1);
  expect(store.getState().reviewResult).toBeNull();
  expect(store.getState().isLoading).toBe(false);
});
