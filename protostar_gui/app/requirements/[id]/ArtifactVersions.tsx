'use client';
import { useEffect, useRef, useState } from 'react';
import { SERVER_URL } from '../../../lib/api';

const TYPES = ['spec', 'plan', 'tasks'] as const;
type ArtifactType = (typeof TYPES)[number];

interface Artifact {
  id: string;
  type: ArtifactType;
  file_path: string;
  version: number;
  created_by: string;
  updated_by: string;
  sha256: string | null;
  input_type: ArtifactType | null;
  input_sha256: string | null;
  updated_at: string;
}

export default function ArtifactVersions({ requirementId }: { requirementId: string }) {
  const [artifacts, setArtifacts] = useState<Artifact[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [openType, setOpenType] = useState<ArtifactType | null>(null);
  const [content, setContent] = useState<string | null>(null);
  const [contentError, setContentError] = useState<string | null>(null);
  const openSeq = useRef(0);

  useEffect(() => {
    let cancelled = false;
    setArtifacts(null);
    setError(null);
    fetch(`${SERVER_URL}/artifacts?requirement_id=${requirementId}`, { credentials: 'include' })
      .then(async (res) => {
        if (cancelled) return;
        if (!res.ok) {
          setError(`产物加载失败 (${res.status})`);
          return;
        }
        setArtifacts((await res.json()) as Artifact[]);
      })
      .catch(() => {
        if (!cancelled) setError('产物加载失败 (网络错误)');
      });
    return () => {
      cancelled = true;
    };
  }, [requirementId]);

  async function openFile(art: Artifact) {
    // 连续点击时只认最后一次请求，丢弃过期响应
    const seq = ++openSeq.current;
    setOpenType(art.type);
    setContent(null);
    setContentError(null);
    try {
      const res = await fetch(`${SERVER_URL}/files?path=${encodeURIComponent(art.file_path)}`, {
        credentials: 'include',
      });
      if (seq !== openSeq.current) return;
      if (!res.ok) {
        setContentError(`无法打开原文 (${res.status})`);
        return;
      }
      const text = await res.text();
      if (seq !== openSeq.current) return;
      setContent(text);
    } catch {
      if (seq === openSeq.current) setContentError('无法打开原文 (网络错误)');
    }
  }

  const byType: Partial<Record<ArtifactType, Artifact>> = {};
  for (const a of artifacts ?? []) byType[a.type] = a;

  return (
    <div style={{ marginTop: 28 }}>
      <h2 style={{ marginBottom: 12, color: 'var(--text)', fontSize: 16, fontWeight: 700 }}>产物版本</h2>
      {error ? (
        <p style={{ color: 'var(--error)' }}>{error}</p>
      ) : artifacts === null ? (
        <p style={{ color: 'var(--text-muted)' }}>加载中…</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>类型</th>
              <th>版本</th>
              <th>SHA</th>
              <th>作者</th>
              <th>首次登记人</th>
              <th>更新时间</th>
              <th>创建依据</th>
            </tr>
          </thead>
          <tbody>
            {TYPES.map((type) => {
              const art = byType[type];
              if (!art) {
                return (
                  <tr key={type}>
                    <td className="mono" style={{ color: 'var(--text-muted)' }}>{type}</td>
                    <td colSpan={6} style={{ color: 'var(--text-muted)' }}>未登记</td>
                  </tr>
                );
              }
              const basisStale =
                art.input_type !== null && byType[art.input_type]?.sha256 !== art.input_sha256;
              return (
                <tr key={type} onClick={() => openFile(art)} style={{ cursor: 'pointer' }}>
                  <td>
                    <button
                      type="button"
                      className="mono"
                      onClick={(e) => {
                        e.stopPropagation();
                        openFile(art);
                      }}
                      style={{
                        background: 'none',
                        border: 'none',
                        padding: 0,
                        cursor: 'pointer',
                        color: 'var(--accent-dark)',
                        font: 'inherit',
                      }}
                    >
                      {type}
                    </button>
                  </td>
                  <td>{art.version}</td>
                  <td className="mono">{art.sha256?.slice(0, 12) ?? '—'}</td>
                  <td>{art.updated_by}</td>
                  <td>{art.created_by}</td>
                  <td className="mono" style={{ fontSize: 12 }}>{art.updated_at}</td>
                  <td>
                    {art.input_type === null ? (
                      '—'
                    ) : (
                      <>
                        <span className="mono">{`${art.input_type} ${art.input_sha256?.slice(0, 12) ?? '—'}`}</span>
                        {basisStale && (
                          <span className="badge badge-warn" style={{ marginLeft: 8 }}>依据版本已更新</span>
                        )}
                      </>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
      {openType !== null && (
        <div style={{ marginTop: 16 }}>
          <div style={{ color: 'var(--text-muted)', fontSize: 13, marginBottom: 6 }}>{openType} 原文</div>
          {contentError ? (
            <p style={{ color: 'var(--error)' }}>{contentError}</p>
          ) : content === null ? (
            <p style={{ color: 'var(--text-muted)' }}>加载中…</p>
          ) : (
            <pre
              style={{
                whiteSpace: 'pre-wrap',
                fontFamily: 'var(--font-mono)',
                fontSize: 12,
                color: 'var(--text)',
                background: 'var(--surface-inset)',
                border: '1px solid var(--border)',
                borderRadius: 'var(--radius)',
                padding: 12,
                maxHeight: 480,
                overflow: 'auto',
              }}
            >
              {content}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}
