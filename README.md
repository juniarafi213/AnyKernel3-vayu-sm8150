# AnyKernel3 for Xiaomi POCO X3 Pro (`vayu` / `bhima`) — SM8150

Repository ini berisi template **AnyKernel3** dan **GitHub Actions workflow** untuk mengkompilasi kernel Linux 4.14 (`sm8150`) dari [`juniarafi213/android_kernel_xiaomi_sm8150`](https://github.com/juniarafi213/android_kernel_xiaomi_sm8150) (branch `17.0`) khusus untuk perangkat **POCO X3 Pro (`vayu` / `bhima`)**.

## Komponen Hasil Build

Workflow mengkompilasi target `Image`, `dtbs`, dan `dtbo.img` menggunakan kombinasi konfigurasi resmi `vayu`:

1. `vendor/sm8150-perf_defconfig`
2. `vendor/debugfs.config` *(jika `disable_debugfs` aktif — default `true`)*
3. `vendor/xiaomi/sm8150-common.config`
4. `vendor/xiaomi/vayu.config`

Paket zip AnyKernel3 yang dihasilkan berisi:

- `Image` — kernel image uncompressed (`CONFIG_BUILD_ARM64_UNCOMPRESSED_KERNEL=y`)
- `dtb` — gabungan DTB base SM8150 Xiaomi (`sm8150-xiaomi.dtb`, `sm8150-v2-xiaomi.dtb`, `sm8150p-xiaomi.dtb`, `sm8150p-v2-xiaomi.dtb`)
- `dtbo.img` — DTBO overlay khusus `vayu` (`vayu-sm8150-overlay.dtbo`, page size `4096`)

## Cara Menjalankan Build (GitHub Actions)

Buka tab **Actions** → **Build Xiaomi SM8150 Kernel (vayu)** → **Run workflow**, lalu pilih opsi berikut:

| Input | Default | Keterangan |
| :--- | :--- | :--- |
| `kernel_repo` | `juniarafi213/android_kernel_xiaomi_sm8150` | Repositori sumber kernel (`owner/repo`) |
| `kernel_branch` | `17.0` | Branch atau tag kernel yang akan di-build |
| `toolchain` | `aosp-clang-r563880c` | Pilihan toolchain (`aosp-clang-r563880c`, `aosp-clang-r547379`, `neutron-clang`) |
| `lto_mode` | `thin` | Mode LTO: `thin` (direkomendasikan di GitHub Actions), `full` (memakai swap ekstra `16G`), atau `none` |
| `disable_debugfs` | `true` | Sertakan `vendor/debugfs.config` (sesuai build ROM produksi) |
| `disable_debug_info` | `true` | Nonaktifkan `CONFIG_DEBUG_INFO` untuk mempercepat LTO (`Image` tetap di-strip) |
| `kbuild_user` | `juniarafi213` | Nilai `KBUILD_BUILD_USER` |
| `kbuild_host` | `github-actions` | Nilai `KBUILD_BUILD_HOST` |
| `create_release` | `false` | Buat GitHub Release otomatis saat build sukses |

Atau jalankan via CLI setelah menambah scope `workflow` (`gh auth refresh -s workflow`):

```bash
gh workflow run build-vayu.yml -R juniarafi213/AnyKernel3-vayu-sm8150
```

## Notifikasi Telegram (Opsional)

Jika ingin menerima notifikasi status dan hasil zip ke Telegram, tambahkan **Repository Secrets** berikut di GitHub (`Settings` → `Secrets and variables` → `Actions`):

- Token bot: `TELEGRAM_TOKEN` *(atau `TG_TOKEN` / `BOT_TOKEN`)*
- Chat ID: `TELEGRAM_CHAT_ID` *(atau `TG_CHAT_ID` / `CHAT_ID`)*

Jika secrets tidak diisi, langkah notifikasi Telegram dilewati otomatis tanpa memengaruhi proses build.

## Kredit

- [osm0sis/AnyKernel3](https://github.com/osm0sis/AnyKernel3) — AnyKernel3 installer framework
- [LineageOS / crDroid / Xiaomi SM8150 Maintainers](https://github.com/juniarafi213/android_kernel_xiaomi_sm8150) — Basis kernel SM8150
