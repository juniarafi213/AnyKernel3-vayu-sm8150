# Build AnyKernel3 dan Telegram

Workflow .github/workflows/build-vayu.yml pada branch ci/e404-scheduler-tests
otomatis menghasilkan ZIP AnyKernel3 untuk vayu/bhima. ZIP menggunakan Image
hasil build, empat DTB dasar dan DTBO khusus vayu. Installer dipin ke commit
d1e8a3cec7c6e8cdcc868fe679ec77043cfb1ead repository ini.

ZIP serta checksum disimpan pada artifact e404-vayu-anykernel3 selama 30 hari.
Ekstrak artifact GitHub terlebih dahulu untuk mengambil ZIP flashable di
dalamnya. Pengujian boot dan stabilitas perangkat masih diperlukan.

## Konfigurasi sekali saja

Pada repository juniarafi213/AnyKernel3-vayu-sm8150, buka Settings → Secrets
and variables → Actions → New repository secret.

| Secret | Isi |
| --- | --- |
| TELEGRAM_BOT_TOKEN | Token bot milikmu dari BotFather |
| TELEGRAM_CHAT_ID | ID grup tujuan, termasuk tanda minus jika ada |
| TELEGRAM_MESSAGE_THREAD_ID | Opsional: ID topic grup tujuan |

Alternatif melalui prompt interaktif gh CLI, tanpa menulis token di argumen:

    gh secret set TELEGRAM_BOT_TOKEN -R juniarafi213/AnyKernel3-vayu-sm8150
    gh secret set TELEGRAM_CHAT_ID -R juniarafi213/AnyKernel3-vayu-sm8150

Bot harus menjadi anggota grup dan boleh mengirim dokumen. Untuk mendapatkan
ID, kirim /build@username_bot_kamu di grup/topic tujuan, lalu dari checkout ini:

    python3 ci/telegram.py chat-id

Helper meminta token dengan input tersembunyi dan hanya menampilkan ID grup
serta ID topic; isi pesan tidak ditampilkan. Helper tidak mengubah webhook
atau memakai offset untuk mengonfirmasi update. Jika bot memakai webhook,
ambil chat.id dan message_thread_id dari handler bot milikmu yang sudah ada.
Jangan menghapus webhook bot yang sedang dipakai.

## Menjalankan build

    gh workflow run build-vayu.yml \
      -R juniarafi213/AnyKernel3-vayu-sm8150 \
      --ref ci/e404-scheduler-tests \
      -f kernel_repo=juniarafi213/android_kernel_xiaomi_sm8150 \
      -f kernel_branch=17.0-e404-sched \
      -f toolchain=aosp-clang-r563880c -f lto_mode=thin \
      -f send_telegram=true

Lewat halaman Actions, pilih branch ci/e404-scheduler-tests pada Run workflow.
send_telegram aktif secara default. Step Telegram mengirim ZIP sebagai
dokumen dengan SHA-256 dan tautan run pada caption, setelah build, packaging
dan upload artifact berhasil. Secret yang belum lengkap membuat pengiriman
dilewati dengan notice. Kesalahan pengiriman terlihat pada step Telegram;
artifact tetap tersedia dan build kernel tidak dibatalkan.

Token dan chat ID tidak ditulis ke source, ZIP atau log. ZIP di atas 50 MB
ditolak helper pengiriman cloud Bot API; gunakan artifact GitHub untuk ZIP
yang melebihi batas tersebut.
