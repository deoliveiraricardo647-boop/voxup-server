const express = require('express');
const multer = require('multer');
const { Storage } = require('@google-cloud/storage');
const cors = require('cors');
const { v4: uuidv4 } = require('uuid');
const { exec } = require('child_process');
const path = require('path');
const fs = require('fs');
const util = require('util');

const execPromise = util.promisify(exec);

const app = express();
app.use(cors());
app.use(express.json());

// Rota pública apontando para /tmp (único local com escrita no Cloud Run)
app.use('/public', express.static('/tmp'));

const PORT = process.env.PORT || 8080;
const BUCKET_NAME = process.env.GCS_BUCKET_NAME;
const STORAGE_MODE = process.env.STORAGE_MODE || 'local';

let storage = null;
if (STORAGE_MODE === 'gcs') {
    storage = new Storage();
}

const uploadDir = path.join('/tmp', 'uploads');
if (!fs.existsSync(uploadDir)) fs.mkdirSync(uploadDir, { recursive: true });
const upload = multer({ dest: uploadDir });

function getBaseUrl(req) {
    const proto = (req.headers['x-forwarded-proto'] || req.protocol).toString();
    const host = req.get('host');
    return `${proto}://${host}`;
}

app.post('/api/harmony', upload.single('audio'), async (req, res) => {
    const file = req.file;
    if (!file) return res.status(400).json({ error: 'Arquivo ausente.' });

    const recordingId = req.body.recordingId || uuidv4();
    const timestamp = Date.now();
    const procDir = path.join('/tmp', `proc_${timestamp}`);

    if (!fs.existsSync(procDir)) fs.mkdirSync(procDir, { recursive: true });

    const inputPath = file.path;
    const normPath = path.join(procDir, 'norm.wav');
    const thirdPath = path.join(procDir, 'third.wav');
    const fifthPath = path.join(procDir, 'fifth.wav');
    const coralPath = path.join(procDir, 'coral.wav');

    try {
        // 1. Normalizar original (Mono 48k)
        await execPromise(`ffmpeg -y -i "${inputPath}" -ac 1 -ar 48000 "${normPath}"`);

        // 2. Gerar Harmonias individuais (Terça +3 semitons e Quinta +7 semitons)
        await execPromise(`ffmpeg -y -i "${normPath}" -af "asetrate=48000*1.189207,aresample=48000,atempo=0.840896" "${thirdPath}"`);
        await execPromise(`ffmpeg -y -i "${normPath}" -af "asetrate=48000*1.334840,aresample=48000,atempo=0.749154" "${fifthPath}"`);

        // 3. Gerar Coral Ultra-Realista (6 Vozes com Detune e Panorama Estéreo)
        const coralFilter =
            "[0:a]volume=1.0,pan=stereo|c0=c0|c1=c0[v1];" +
            "[1:a]volume=0.30,adelay=18|18,pan=stereo|c0=c0|c1=0.6*c0[v2];" +
            "[2:a]volume=0.28,adelay=32|32,pan=stereo|c0=0.6*c0|c1=c0[v3];" +
            "[0:a]volume=0.22,adelay=12|12,asetrate=48000*1.0012,atempo=0.9988,pan=stereo|c0=c0|c1=0.3*c0[v4];" +
            "[0:a]volume=0.22,adelay=27|27,asetrate=48000*0.9983,atempo=1.0017,pan=stereo|c0=0.3*c0|c1=c0[v5];" +
            "[0:a]volume=0.25,adelay=20|20,asetrate=48000*0.6674,atempo=1.4983,pan=stereo|c0=c0|c1=c0[v6];" +
            "[v1][v2][v3][v4][v5][v6]amix=inputs=6:normalize=0,aecho=0.6:0.5:60:0.2,alimiter=limit=0.97";

        await execPromise(`ffmpeg -y -i "${normPath}" -i "${thirdPath}" -i "${fifthPath}" -filter_complex "${coralFilter}" -c:a pcm_s16le -ar 48000 "${coralPath}"`);

        let originalUrl, thirdUrl, fifthUrl, coralUrl;

        if (STORAGE_MODE === 'gcs' && storage && BUCKET_NAME) {
            const bucket = storage.bucket(BUCKET_NAME);
            const uploadFile = async (localPath, destName) => {
                await bucket.upload(localPath, {
                    destination: destName,
                    metadata: { contentType: 'audio/wav' }
                });
                return `https://storage.googleapis.com/${BUCKET_NAME}/${destName}`;
            };

            const prefix = `harmonies/${recordingId}`;
            [originalUrl, thirdUrl, fifthUrl, coralUrl] = await Promise.all([
                uploadFile(normPath, `${prefix}/${timestamp}_orig.wav`),
                uploadFile(thirdPath, `${prefix}/${timestamp}_third.wav`),
                uploadFile(fifthPath, `${prefix}/${timestamp}_fifth.wav`),
                uploadFile(coralPath, `${prefix}/${timestamp}_coral.wav`)
            ]);
        } else {
            // Modo local/fallback para Cloud Run: expor via /public
            const baseUrl = getBaseUrl(req);

            const exposeFile = (srcPath, suffix) => {
                const fileName = `rec_${recordingId}_${timestamp}_${suffix}.wav`;
                const destPath = path.join('/tmp', fileName);
                fs.copyFileSync(srcPath, destPath);
                return `${baseUrl}/public/${fileName}`;
            };

            originalUrl = exposeFile(normPath, 'orig');
            thirdUrl = exposeFile(thirdPath, 'third');
            fifthUrl = exposeFile(fifthPath, 'fifth');
            coralUrl = exposeFile(coralPath, 'coral');
        }

        res.json({ recordingId, originalUrl, thirdUrl, fifthUrl, coralUrl });

    } catch (error) {
        console.error('Erro:', error.message);
        res.status(500).json({ error: 'Falha no processamento' });
    } finally {
        if (fs.existsSync(inputPath)) fs.unlinkSync(inputPath);
        // Remove a pasta temporária de processamento, mas mantém os arquivos copiados para /tmp
        if (fs.existsSync(procDir)) fs.rmSync(procDir, { recursive: true, force: true });
    }
});

app.get('/api/health', (req, res) => res.json({ ok: true }));

app.listen(PORT, '0.0.0.0', () => console.log(`VoxUp Server na porta ${PORT}`));
