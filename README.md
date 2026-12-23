# Lab Peluang
Simulasi 8 distribusi probabilitas (Flask + SciPy + Gemini).

## Menjalankan
1. `pip install -r requirements.txt`
2. Salin `.env.example` menjadi `.env`, isi API key dari https://aistudio.google.com
3. `python app.py` lalu buka http://127.0.0.1:5000

## Deploy (misal Render)
Build: `pip install -r requirements.txt` | Start: `gunicorn --timeout 120 app:app`
Isi GEMINI_API_KEY di Environment Variables. Jangan unggah `.env` ke GitHub.

## Catatan
- Angka dihitung SciPy (akurat); AI membuat rangkuman dan studi kasus.
- Gamma memakai parameter skala β (mean = αβ). Geometrik: k = percobaan ke-k saat sukses pertama.
- Rumus (KaTeX) dan font dimuat dari CDN, jadi butuh internet.
