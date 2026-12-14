export type NodeType = 'intake' | 'artifact' | 'gate' | 'run' | 'output';
export type PhaseId = 'intake' | 'artifacts' | 'execution';
export type LaneId = 'pipeline' | 'approver';
export type NodeStatus = 'pending' | 'active' | 'done' | 'blocked' | 'approved';

export interface PipelineNode {
  id: string;
  label: string;
  sublabel: string;
  type: NodeType;
  col: number;
  lane: LaneId;
  phase: PhaseId;
}

export interface PipelineEdge {
  from: string;
  to: string;
}

// 布局常量
export const COL_W = 148;   // 列宽
export const ROW_H = 90;    // 行高（lane 间距）
export const NODE_W = 112;
export const NODE_H = 52;
export const GATE_R = 28;   // 菱形外接圆半径
export const PAD_X = 32;
export const PAD_Y = 40;

export const LANE_ORDER: LaneId[] = ['approver', 'pipeline'];

export function nodeColor(type: NodeType, status?: NodeStatus): string {
  if (status === 'done' || status === 'approved') return '#16a34a';
  if (status === 'active') return '#2563eb';
  if (status === 'blocked') return '#dc2626';
  switch (type) {
    case 'gate':     return '#7c3aed';
    case 'artifact': return '#0369a1';
    case 'run':      return '#0891b2';
    case 'output':   return '#059669';
    default:         return '#374151';
  }
}

export function nodePos(node: PipelineNode): { cx: number; cy: number } {
  const laneIdx = LANE_ORDER.indexOf(node.lane);
  return {
    cx: PAD_X + node.col * COL_W + NODE_W / 2,
    cy: PAD_Y + laneIdx * ROW_H + NODE_H / 2,
  };
}
