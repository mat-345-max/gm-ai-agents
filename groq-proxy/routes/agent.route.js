const express = require('express');
const {
  proxyAgentChat,
  getAgentMemory,
  persistAgentMemory,
  clearAgentMemory
} = require('../services/agent.service');

const router = express.Router();

router.post('/chat', async (req, res) => {
  try {
    const result = await proxyAgentChat(req.body);
    return res.json(result);
  } catch (error) {
    console.error('Error interno Agent Chat:', error);
    return res.status(500).json({
      error: 'Error interno Agent Chat',
      detail: error.message
    });
  }
});

router.get('/memory/:sessionId', async (req, res) => {
  try {
    const result = await getAgentMemory(req.params.sessionId);
    return res.json(result);
  } catch (error) {
    console.error('Error interno Agent Memory:', error);
    return res.status(500).json({
      error: 'Error interno Agent Memory',
      detail: error.message
    });
  }
});

router.post('/memory/:sessionId/persist', async (req, res) => {
  try {
    const result = await persistAgentMemory(req.params.sessionId);
    return res.json(result);
  } catch (error) {
    console.error('Error interno Agent Memory Persist:', error);
    return res.status(500).json({
      error: 'Error interno Agent Memory Persist',
      detail: error.message
    });
  }
});

router.delete('/memory/:sessionId', async (req, res) => {
  try {
    const result = await clearAgentMemory(req.params.sessionId);
    return res.json(result);
  } catch (error) {
    console.error('Error interno Agent Memory Delete:', error);
    return res.status(500).json({
      error: 'Error interno Agent Memory Delete',
      detail: error.message
    });
  }
});

module.exports = router;