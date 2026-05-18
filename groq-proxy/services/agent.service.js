const agentApiBaseUrl = process.env.AGENT_API_URL || 'http://127.0.0.1:8011';

async function parseJsonSafe(response) {
  const text = await response.text();
  return text.trim() ? JSON.parse(text) : {};
}

async function proxyAgentChat(payload) {
  const response = await fetch(`${agentApiBaseUrl}/agent/run`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(payload || {})
  });

  const data = await parseJsonSafe(response);

  if (!response.ok) {
    throw new Error(data?.detail || `agent_chat_status_${response.status}`);
  }

  return data;
}

async function getAgentMemory(sessionId) {
  const response = await fetch(
    `${agentApiBaseUrl}/agent/memory/${encodeURIComponent(sessionId)}`,
    {
      method: 'GET'
    }
  );

  const data = await parseJsonSafe(response);

  if (!response.ok) {
    throw new Error(data?.detail || `agent_memory_status_${response.status}`);
  }

  return data;
}

async function persistAgentMemory(sessionId) {
  const response = await fetch(
    `${agentApiBaseUrl}/agent/memory/${encodeURIComponent(sessionId)}/persist`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({})
    }
  );

  const data = await parseJsonSafe(response);

  if (!response.ok) {
    throw new Error(data?.detail || `agent_memory_persist_status_${response.status}`);
  }

  return data;
}

async function clearAgentMemory(sessionId) {
  const response = await fetch(
    `${agentApiBaseUrl}/agent/memory/${encodeURIComponent(sessionId)}`,
    {
      method: 'DELETE'
    }
  );

  const data = await parseJsonSafe(response);

  if (!response.ok) {
    throw new Error(data?.detail || `agent_memory_delete_status_${response.status}`);
  }

  return data;
}

module.exports = {
  proxyAgentChat,
  getAgentMemory,
  persistAgentMemory,
  clearAgentMemory
};