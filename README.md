# Peningkatan Keterbacaan Aksara pada Prasasti Bersejarah Menggunakan Peningkatan Kontras Adaptif dan Penapisan Morfologi

Program Python untuk memperjelas guratan pada foto prasasti. Hasilnya berupa citra grayscale dengan ukuran piksel yang sama dengan foto setelah orientasi EXIF diterapkan.

## Menjalankan program

Jalankan perintah ini dari folder repo dengan Python 3.10 atau yang lebih baru. Ganti `data/prasasti.jpg` dengan path foto Anda.

```powershell
python -m pip install -e .
python -m prasasti data/prasasti.jpg hasil/prasasti.png --stages hasil/tahapan
```

Opsi `--stages` menyimpan `01-grayscale.png` dan `02-clahe.png`. Bandingkan keduanya dengan `hasil/prasasti.png` pada potongan aksara yang sama untuk melihat pengaruh setiap langkah.

```powershell
python -m prasasti data/prasasti.jpg hasil/guratan-gelap.png --polarity dark --kernel-size 21 --strength 1.2
python -m prasasti data/prasasti.jpg hasil/clahe-saja.png --strength 0
python -m prasasti --help
```

| Opsi | Nilai awal | Penggunaan |
| --- | --- | --- |
| `--clip-limit` | `2.0` | Atur batas penguatan kontras lokal. |
| `--tile-grid` | `8` | Atur jumlah petak CLAHE per sumbu. |
| `--kernel-size` | `15` | Gunakan ukuran ganjil. Sesuaikan dengan lebar guratan dalam piksel. |
| `--strength` | `0.8` | Atur bobot morfologi dalam rentang 0–4. Gunakan 0 untuk pembanding CLAHE. |
| `--polarity` | `both` | Pilih `dark` untuk guratan gelap, `bright` untuk guratan terang, atau `both` untuk keduanya. |

## Metode

1. Konversi foto ke grayscale dan jalankan *Contrast Limited Adaptive Histogram Equalization* (CLAHE) untuk memperkuat kontras lokal. [Dokumentasi CLAHE OpenCV](https://docs.opencv.org/4.x/d5/daf/tutorial_py_histogram_equalization.html)
2. Gunakan kernel elips untuk mengekstrak respons *black-hat* pada guratan gelap dan *top-hat* pada guratan terang. Kurangi respons gelap dan tambahkan respons terang pada citra CLAHE sesuai bobot yang dipilih. [Dokumentasi morfologi OpenCV](https://docs.opencv.org/4.x/d9/d61/tutorial_py_morphological_ops.html)

Untuk evaluasi keterbacaan, pilih wilayah dengan aksara dan wilayah tekstur batu pada foto yang sama. Bandingkan tiga tahap pada skala yang sama. Periksa apakah guratan lebih mudah diikuti dan apakah tekstur batu ikut menguat. Simpan foto sumber dan parameter agar setiap hasil dapat diulang.
