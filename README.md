---
title: PapapMedia
emoji: 🎬
colorFrom: gray
colorTo: slate
sdk: docker
app_port: 7860
---

# PapapMedia — TeraBox Viewer, Downloader, HD Media & Anti-Kompresi Sosmed

Aplikasi web lokal untuk membuka/memutar file **TeraBox** tanpa APK, mengunduh video/audio dari **YouTube**, **TikTok**, **Instagram**, dan **Facebook**, meningkatkan kualitas video & foto ke **HD / 2K / 4K**, serta mengoptimalkan media agar tidak rusak terkena kompresi saat diunggah ke media sosial.

## Fitur Utama

- **TeraBox File & Video Viewer (Tanpa APK)**
  - Membuka folder share TeraBox, pratinjau file (video, audio, gambar, PDF, teks/kode), dan Pemutar Web bawaan.
- **YouTube, TikTok, Instagram & Facebook Downloader**
  - Pilihan kualitas video MP4 serta ekstraksi audio MP3 via `yt-dlp` + FFmpeg bawaan.
- **HD-in Video & HD-in Foto**
  - Upscale video ke **1080p Full HD**, **1440p 2K**, atau **2160p 4K** (+ opsi **60 FPS**).
  - Upscale foto hingga **4x** (maks. 8192px) menggunakan Lanczos + UnsharpMask dengan koreksi orientasi EXIF otomatis.
- **Anti-Kompresi Sosmed (Video & Foto)**
  - Transcode ke profil H.264/BT.709 & JPEG 4:4:4 optimal untuk **Instagram**, **TikTok**, **WhatsApp**, dan **Facebook**.
- **Akses dari HP (Satu Wi-Fi / LAN)**
  - Server berjalan pada `0.0.0.0:8000` sehingga bisa dibuka langsung dari browser HP melalui IP lokal PC.

## Cara Menjalankan (Bisa Diakses dari PC & HP)

1. Install dependensi:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

2. Jalankan server agar terbuka untuk jaringan Wi-Fi lokal:
   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

3. Buka di PC: `http://127.0.0.1:8000`  
   Buka di HP (Wi-Fi yang sama): klik tombol **Buka di HP** pada pojok kanan atas web untuk melihat alamat `http://<IP-Lokal-PC>:8000`.

4. Jika HP belum bisa mengakses karena Windows Firewall, jalankan PowerShell (Run as Administrator):
   ```powershell
   New-NetFirewallRule -DisplayName "PapapMedia Port 8000" -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow
   ```

## Deploy ke Cloud (Jalan Tanpa Nyalain Laptop)

Karena server lokal berjalan di laptop/PC Anda, server akan ikut mati saat laptop dimatikan. Agar **PapapMedia** aktif 24/7 dan bisa diakses dari HP/mana saja tanpa menyalakan laptop:

1. Unggah folder proyek ini ke repository **GitHub** Anda (`.env` sudah masuk `.gitignore` agar cookie pribadi aman).
2. Buka **Render** (`render.com`) atau **Railway** (`railway.app`), pilih **New Web Service** / **Deploy from GitHub**.
3. File `Dockerfile` dan `render.yaml` sudah tersedia sehingga Render/Railway otomatis memasang Python + FFmpeg dan menjalankan `PapapMedia` pada port cloud (`healthCheckPath: /api/health`).
4. (Opsional) Jika ingin mengunduh file TeraBox tertentu di cloud, tambahkan environment variable `TERABOX_NDUS` pada dashboard Render/Railway.

