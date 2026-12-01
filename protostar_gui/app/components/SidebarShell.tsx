'use client';
import { useState } from 'react';
import SidebarNav from './SidebarNav';

// 折叠切换图标
function PanelIcon({ collapsed }: { collapsed: boolean }) {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <rect x="3" y="3" width="18" height="18" rx="2" />
      <path d="M9 3v18" />
      {collapsed
        ? <path d="M14 9l3 3-3 3" />
        : <path d="M14 15l-3-3 3-3" />}
    </svg>
  );
}

export default function SidebarShell() {
  const [collapsed, setCollapsed] = useState(false);

  const w = collapsed ? 'var(--sidebar-collapsed-w)' : 'var(--sidebar-w)';

  return (
    <aside style={{
      width: w,
      minWidth: w,
      flexShrink: 0,
      background: 'var(--surface)',
      boxShadow: '4px 0 20px rgba(102,180,220,0.12)',
      display: 'flex',
      flexDirection: 'column',
      padding: '24px 0 20px',
      position: 'sticky',
      top: 0,
      height: '100vh',
      overflowY: 'auto',
      overflowX: 'hidden',
      transition: 'width 0.18s ease, min-width 0.18s ease',
    }}>
      {/* Logo 行 */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        gap: collapsed ? 0 : 10,
        padding: collapsed ? '0 0 20px' : '0 16px 20px',
        justifyContent: collapsed ? 'center' : 'flex-start',
      }}>
        <div style={{
          width: 36, height: 36, borderRadius: '50%',
          background: 'var(--accent-gradient)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          boxShadow: '0 4px 12px rgba(102,204,255,0.4)',
          fontSize: 18, flexShrink: 0,
        }}>✦</div>
        {!collapsed && (
          <div style={{ fontWeight: 700, fontSize: 15, color: 'var(--text)', letterSpacing: '-0.01em', whiteSpace: 'nowrap' }}>
            Protostar
          </div>
        )}
      </div>

      {/* 导航 */}
      <SidebarNav collapsed={collapsed} />

      {/* 页脚：折叠按钮 + 用户 */}
      <div style={{
        padding: collapsed ? '12px 0 0' : '12px 10px 0',
        borderTop: '1px solid var(--border)',
        display: 'flex',
        flexDirection: 'column',
        gap: 4,
      }}>
        <button
          onClick={() => setCollapsed(c => !c)}
          title={collapsed ? '展开侧边栏' : '折叠侧边栏'}
          style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: collapsed ? 'center' : 'flex-start',
            gap: 10,
            padding: collapsed ? '8px 0' : '8px 10px',
            borderRadius: 'var(--radius-sm)',
            border: 'none',
            background: 'transparent',
            color: 'var(--text-faint)',
            cursor: 'pointer',
            fontSize: 13,
            width: '100%',
            transition: 'background 0.12s, color 0.12s',
          }}
        >
          <PanelIcon collapsed={collapsed} />
          {!collapsed && '折叠'}
        </button>

        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: 10,
          padding: collapsed ? '4px 0' : '4px 6px',
          justifyContent: collapsed ? 'center' : 'flex-start',
        }}>
          <div style={{
            width: 32, height: 32, borderRadius: '50%',
            background: 'var(--accent-gradient)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 13, color: '#fff', fontWeight: 700, flexShrink: 0,
          }}>M</div>
          {!collapsed && (
            <div style={{ fontSize: 13, fontWeight: 500, color: 'var(--text)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              用户
            </div>
          )}
        </div>
      </div>
    </aside>
  );
}
