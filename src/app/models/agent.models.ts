export type AgentMode = 'faq' | 'recommendation' | 'catalog' | 'document';

export interface AgentTrace {
  participants: string[];
  intent: string;
  tool_names: string[];
  memory_used: boolean;
  notes: string[];
}

export interface AgentPlanStep {
  step_number: number;
  title: string;
  description: string;
  status: 'pending' | 'completed' | 'failed' | 'skipped';
}

export interface AgentToolExecution {
  tool_name: string;
  tool_input: Record<string, unknown>;
  tool_output: string;
  success: boolean;
}

export interface AgentMemoryMessage {
  role: 'system' | 'user' | 'assistant' | 'tool';
  content: string;
  created_at: string;
}

export interface AgentMemorySnapshot {
  session_id: string;
  turns: AgentMemoryMessage[];
  summary: string;
}

export interface AgentChatRequest {
  session_id: string;
  user_message: string;
  debug: boolean;
  metadata: Record<string, unknown>;
}

export interface AgentChatResponse {
  session_id: string;
  answer: string;
  plan: AgentPlanStep[];
  tools_used: AgentToolExecution[];
  memory: AgentMemorySnapshot | null;
  next_action: string;
  success: boolean;
  trace: AgentTrace | null;
}