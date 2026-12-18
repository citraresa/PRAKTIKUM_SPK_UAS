
import streamlit as st
import pandas as pd
import joblib

# Konfigurasi halaman
st.set_page_config(
    page_title="Rekomendasi Penginapan Bali",
    page_icon="🏨",
    layout="wide"
)

# Memuat dataset
@st.cache_data
def load_data():
    data = joblib.load("data_penginapan.pkl")
    return data

df = load_data()

# Memastikan daftar fasilitas berbentuk list
def siapkan_fasilitas(data):
    if isinstance(data, list):
        return [str(x).strip() for x in data if str(x).strip()]

    if isinstance(data, str):
        return [
            x.strip()
            for x in data.split("|")
            if x.strip()
        ]

    return []

df["Daftar_Fasilitas"] = df["Daftar_Fasilitas"].apply(
    siapkan_fasilitas
)

# Menghitung Jaccard Similarity
def jaccard_similarity(set1, set2):
    irisan = set1.intersection(set2)
    gabungan = set1.union(set2)

    if not gabungan:
        return 0

    return len(irisan) / len(gabungan)


# Membuat set atribut penginapan
def buat_set_atribut(row, harga_min, harga_max):
    atribut = {
        "Fasilitas: " + fasilitas
        for fasilitas in row["Daftar_Fasilitas"]
    }

    harga = pd.to_numeric(
        row["Price Starts From"],
        errors="coerce"
    )

    if pd.notna(harga) and harga_min <= harga <= harga_max:
        atribut.add(f"Harga: {harga_min}-{harga_max}")

    if pd.notna(row["Location"]):
        atribut.add(
            "Lokasi: " + str(row["Location"]).strip().lower()
        )

    if pd.notna(row["Category"]):
        atribut.add(
            "Kategori: " + str(row["Category"]).strip().lower()
        )

    return atribut


# Tampilan aplikasi
st.title("🏨 Sistem Rekomendasi Penginapan Bali")

st.write(
    "Temukan penginapan yang sesuai dengan kebutuhan "
    "dan preferensi wisata Anda menggunakan metode "
    "Content-Based Filtering dengan Jaccard Similarity."
)

st.divider()

st.subheader("Masukkan Preferensi Penginapan")

# Mengambil pilihan dari dataset
semua_fasilitas = sorted({
    fasilitas
    for daftar in df["Daftar_Fasilitas"]
    for fasilitas in daftar
})

daftar_lokasi = sorted(
    df["Location"].dropna().astype(str).unique().tolist()
)

daftar_kategori = sorted(
    df["Category"].dropna().astype(str).unique().tolist()
)

# Input preferensi pengguna
fasilitas_dipilih = st.multiselect(
    "Pilih Fasilitas",
    options=semua_fasilitas
)

kolom1, kolom2 = st.columns(2)

with kolom1:
    harga_min = st.number_input(
        "Harga Minimum (Rp)",
        min_value=0,
        value=2_000_000,
        step=100_000
    )

with kolom2:
    harga_max = st.number_input(
        "Harga Maksimum (Rp)",
        min_value=0,
        value=8_000_000,
        step=100_000
    )

lokasi_dipilih = st.selectbox(
    "Pilih Lokasi",
    options=["Semua Lokasi"] + daftar_lokasi
)

kategori_dipilih = st.selectbox(
    "Pilih Kategori",
    options=["Semua Kategori"] + daftar_kategori
)

# Tombol pencarian
if st.button("Cari Rekomendasi", type="primary"):

    if harga_min > harga_max:
        st.error("Harga minimum tidak boleh lebih besar dari harga maksimum.")

    else:
        # Membentuk preferensi pengguna
        preferensi_pengguna = {
            "Fasilitas: " + fasilitas
            for fasilitas in fasilitas_dipilih
        }

        preferensi_pengguna.add(
            f"Harga: {harga_min}-{harga_max}"
        )

        if lokasi_dipilih != "Semua Lokasi":
            preferensi_pengguna.add(
                "Lokasi: " + lokasi_dipilih.strip().lower()
            )

        if kategori_dipilih != "Semua Kategori":
            preferensi_pengguna.add(
                "Kategori: " + kategori_dipilih.strip().lower()
            )

        # Membentuk set atribut setiap penginapan
        hasil = df.copy()

        hasil["Set_Atribut"] = hasil.apply(
            lambda row: buat_set_atribut(
                row,
                harga_min,
                harga_max
            ),
            axis=1
        )

        # Menghitung Jaccard Similarity
        hasil["Similaritas"] = hasil["Set_Atribut"].apply(
            lambda atribut: jaccard_similarity(
                preferensi_pengguna,
                atribut
            )
        )

        hasil["Similaritas_Persen"] = (
            hasil["Similaritas"] * 100
        ).round(2)

        # Mengurutkan hasil rekomendasi
        hasil = hasil.sort_values(
            by="Similaritas",
            ascending=False,
            kind="stable"
        ).reset_index(drop=True)

        hasil["Ranking"] = range(1, len(hasil) + 1)

        # Mengambil 10 rekomendasi teratas
        hasil_top_10 = hasil.head(10)

        st.divider()
        st.subheader("Hasil Rekomendasi Top 10")

        st.write(
            f"Ditemukan {len(hasil_top_10)} rekomendasi "
            "berdasarkan preferensi Anda."
        )

        for _, row in hasil_top_10.iterrows():
            with st.container(border=True):
                st.markdown(
                    f"### {int(row['Ranking'])}. {row['Title']}"
                )

                st.write(
                    f"**Harga:** {row['Price Starts From']}"
                )
                st.write(f"**Rating:** {row['Rating']}")
                st.write(f"**Lokasi:** {row['Location']}")
                st.write(f"**Kategori:** {row['Category']}")
                st.write(
                    "**Fasilitas:** "
                    + ", ".join(row["Daftar_Fasilitas"])
                )

                st.progress(
                    min(
                        max(float(row["Similaritas_Persen"]) / 100, 0),
                        1
                    )
                )

                st.write(
                    f"**Nilai Similaritas: "
                    f"{row['Similaritas_Persen']}%**"
                )
