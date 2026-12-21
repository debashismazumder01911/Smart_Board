import express from 'express';
import path from 'node:path';
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PORT = 3000;

async function startServer() {
  const app = express();

  const resolveZipPath = () => {
    const candidates = [
      path.join(__dirname, 'Smart-Board-Pro-ICT', 'output', 'Smart_Board_Pro_ICT.zip'),
      path.join(__dirname, 'public', 'Smart_Board_Pro_ICT.zip'),
    ];
    return candidates.find((p) => fs.existsSync(p));
  };

  app.get(['/Smart_Board_Pro_ICT.zip', '/api/download-zip'], (_req, res) => {
    const zipPath = resolveZipPath();
    if (!zipPath) {
      res.status(404).json({ error: 'Release archive not found.' });
      return;
    }
    res.download(zipPath, 'Smart_Board_Pro_ICT.zip');
  });

  if (process.env.NODE_ENV === 'production') {
    const distDir = path.join(__dirname, 'dist');
    app.use(express.static(distDir));
    app.get('*', (_req, res) => {
      res.sendFile(path.join(distDir, 'index.html'));
    });
  } else {
    const { createServer: createViteServer } = await import('vite');
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  }

  app.listen(PORT, '0.0.0.0', () => {
    console.log(`Smart Board Pro ICT distribution server running on http://0.0.0.0:${PORT}`);
  });
}

startServer();
