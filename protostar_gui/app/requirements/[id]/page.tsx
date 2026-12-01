'use client';
import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import { SERVER_URL } from '../../../lib/api';
import ArtifactVersions from './ArtifactVersions';

const TYPE_LABELS: Record<string, string> = {
  feature: '需求',
  bug: '漏洞',
  improvement: '改进',
  research: '调研',
};

const PRIORITY_CLASS: Record<string, string> = {
  P0: 'badge badge-err',
  P1: 'badge badge-warn',
  P2: 'badge',
};

export default function RequirementDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [req, setReq] = useState<Record<string, any> | null>(null);
  const [status, setStatus] = useState<number | null>(null);

  useEffect(() => {
    let cancelled = false;
    setReq(null);
    setStatus(null);
    fetch(`${SERVER_URL}/requirements/${id}`, { credentials: 'include' })
      .then(async (res) => {
        if (cancelled) return;
        if (!res.ok) {
          setStatus(res.status);
          return;
        }
        setReq(await res.json());
      })
      .catch(() => {
        if (!cancelled) setStatus(0);
      });
    return () => {
      cancelled = true;
    };
  }, [id]);

  if (status !== null) return <p>需求未找到 ({status})</p>;
  if (req === null) return <p style={{ color: 'var(--text-muted)' }}>加载中…</p>;
  return (
    <div className="nm-card" style={{ maxWidth: 640 }}>
      <h1 style={{ marginBottom: 20, color: 'var(--text)', fontSize: 20, fontWeight: 700 }}>需求详情</h1>
      <table>
        <tbody>
          <tr>
            <td style={{ color: 'var(--text-muted)', fontSize: 13, width: 100 }}>ID</td>
            <td style={{ color: 'var(--text)', fontWeight: 500 }}>{req.id}</td>
          </tr>
          <tr>
            <td style={{ color: 'var(--text-muted)', fontSize: 13 }}>编号</td>
            <td style={{ color: 'var(--accent-dark)', fontWeight: 500 }}>
              <span className="mono">{req.display_number}</span>
            </td>
          </tr>
          <tr>
            <td style={{ color: 'var(--text-muted)', fontSize: 13 }}>标题</td>
            <td style={{ color: 'var(--text)', fontWeight: 500 }}>{req.title}</td>
          </tr>
          <tr>
            <td style={{ color: 'var(--text-muted)', fontSize: 13 }}>范围</td>
            <td style={{ color: 'var(--text)', fontWeight: 500 }}>{req.scope}</td>
          </tr>
          <tr>
            <td style={{ color: 'var(--text-muted)', fontSize: 13 }}>类型</td>
            <td>
              <span className="badge badge-accent">{TYPE_LABELS[req.type as string] ?? req.type}</span>
            </td>
          </tr>
          <tr>
            <td style={{ color: 'var(--text-muted)', fontSize: 13 }}>优先级</td>
            <td>
              <span className={PRIORITY_CLASS[req.priority as string] ?? 'badge'}>
                {req.priority}
              </span>
            </td>
          </tr>
          <tr>
            <td style={{ color: 'var(--text-muted)', fontSize: 13 }}>状态</td>
            <td style={{ color: 'var(--text)', fontWeight: 500 }}>{req.status}</td>
          </tr>
          <tr>
            <td style={{ color: 'var(--text-muted)', fontSize: 13 }}>创建时间</td>
            <td style={{ color: 'var(--text)', fontWeight: 500 }}>{req.created_at}</td>
          </tr>
        </tbody>
      </table>
      <ArtifactVersions requirementId={req.id} />
    </div>
  );
}
