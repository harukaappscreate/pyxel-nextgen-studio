const express = require('express');
const cors = require('cors');
const fs = require('fs');
const path = require('path');

const app = express();
const PORT = process.env.PORT || 3000;
const DB_FILE = path.join(__dirname, 'sessions.json');

app.use(cors());
app.use(express.json());

// 静的ファイルの提供 (Web Player)
app.use(express.static(path.join(__dirname, 'public')));

// データの読み込み
function readData() {
  if (!fs.existsSync(DB_FILE)) {
    return {};
  }
  try {
    const raw = fs.readFileSync(DB_FILE, 'utf-8');
    return JSON.parse(raw);
  } catch (err) {
    return {};
  }
}

// データの書き込み
function writeData(data) {
  fs.writeFileSync(DB_FILE, JSON.stringify(data, null, 2), 'utf-8');
}

// 1. コードの保存用 API (UPSERT)
app.post('/api/sessions', (req, res) => {
  const { channel_id, code } = req.body;
  if (!channel_id || !code) {
    return res.status(400).json({ error: "Missing channel_id or code" });
  }

  const data = readData();
  data[channel_id] = { channel_id, code };
  writeData(data);

  console.log(`Saved session for channel_id: ${channel_id}`);
  res.json({ success: true });
});

// 2. コードの取得用 API (SELECT)
app.get('/api/sessions/:channel_id', (req, res) => {
  const { channel_id } = req.params;
  const data = readData();

  if (!data[channel_id]) {
    return res.status(404).json({ error: "Session not found" });
  }

  res.json(data[channel_id]);
});

// 全てのリクエストを index.html へフォールバック (SPA対応)
app.get('*', (req, res) => {
  res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

app.listen(PORT, () => {
  console.log(`🚀 Server running on http://localhost:${PORT}`);
});
