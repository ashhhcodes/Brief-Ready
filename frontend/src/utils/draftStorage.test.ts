import { describe, expect, it } from 'vitest';
import { createDraftSnapshot, isApprovalSnapshotUnverified, parseDraftText } from './draftStorage';

const base = () => createDraftSnapshot({ originalBrief: 'Build Home.', replies: [{ label: 'R1', text: 'Launch ASAP.' }], manualEdits: { pages: 'Home' }, proposedItems: [], approvals: [] }, new Date('2027-01-01T00:00:00.000Z'));

describe('versioned local draft files', () => {
  it('round trips the app draft schema', () => {
    const snapshot = base();
    expect(parseDraftText(JSON.stringify(snapshot))).toEqual(snapshot);
  });
  it('rejects malformed JSON, oversized files, and unsupported schemas', () => {
    expect(() => parseDraftText('{')).toThrow(/valid JSON/);
    expect(() => parseDraftText(' '.repeat(1_000_001))).toThrow(/larger than 1 MB/);
    expect(() => parseDraftText(JSON.stringify({ ...base(), schemaVersion: 2 }))).toThrow(/not a supported/);
    expect(() => parseDraftText(JSON.stringify({ ...base(), replies: [{ label: 1, text: null }] }))).toThrow(/replies are malformed/);
  });
  it('marks saved approvals as unverified metadata, never as trusted approval state', () => {
    const approval = { itemId: 'task-pages', fieldId: 'pages', sourceIndex: 0, evidenceIds: ['ev-pages'], approvedAtRevision: 3, text: 'Home', humanConfirmed: true };
    const snapshot = parseDraftText(JSON.stringify({ ...base(), approvals: [approval] }));
    expect(isApprovalSnapshotUnverified(snapshot)).toBe(true);
    expect(snapshot.approvals[0].humanConfirmed).toBe(true);
  });
});
