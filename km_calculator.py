import pandas as pd
import math
from math import radians, cos, sin, asin, sqrt

def haversine(lon1, lat1, lon2, lat2):
    """
    İki nokta arasındaki mesafeyi km cinsinden Haversine formülü ile hesaplar
    Koordinatlar: latitude, longitude formatında olmalıdır
    """
    # Dereceyi radyana çevir
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    
    # Haversine formülü
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a))
    r = 6371  # Dünya'nın yarıçapı (km)
    
    return c * r

def load_coordinates(coord_file):
    """
    Koordinat dosyasını yükle ve lokasyon -> (lat, lon) şeklinde dictionary oluştur
    """
    df_coord = pd.read_csv(coord_file, delimiter=';', encoding='utf-8')
    coord_dict = {}
    
    for idx, row in df_coord.iterrows():
        location = row['Bölge Adı'].strip()
        coord_str = row['Son Koordinat'].strip()
        
        try:
            lat, lon = map(float, coord_str.split(','))
            coord_dict[location] = (lat, lon)
        except:
            pass
    
    return coord_dict

def find_best_match(location, coord_dict):
    """
    Lokasyon adını koordinat sözlüğünde bul
    Kesin eşleşme yoksa benzer adları ara
    """
    location = location.strip()
    
    # Kesin eşleşme
    if location in coord_dict:
        return coord_dict[location]
    
    # Büyük/küçük harf duyarsız eşleşme
    for key in coord_dict:
        if key.upper() == location.upper():
            return coord_dict[key]
    
    # Kısmi eşleşme
    location_upper = location.upper()
    for key in coord_dict:
        if location_upper in key.upper() or key.upper() in location_upper:
            return coord_dict[key]
    
    return None

def calculate_km_for_file(input_file, coord_file, output_file):
    """
    Ana fonksiyon: KM hesaplaması yap
    """
    # Dosyaları yükle
    df = pd.read_csv(input_file, delimiter=';', encoding='utf-8')
    coord_dict = load_coordinates(coord_file)
    
    print(f"Toplam {len(coord_dict)} lokasyon koordinatı yüklendi")
    print(f"İşlenecek {len(df)} satır bulundu\n")
    
    km_values = []
    
    for idx, row in df.iterrows():
        baslangic = row['Başlangıç Noktası']
        bitis = row['Bitiş Noktası']
        urun = row['Ürün']
        
        # AYLAK SRT satırlarını işle
        if pd.isna(urun) or urun == '' or 'AYLAK' in str(urun).upper():
            # AYLAK SRT için: bir önceki işin bitiş noktası ile bir sonraki işin başlangıç noktası arasındaki mesafe
            if idx > 0 and idx < len(df) - 1:
                prev_row = df.iloc[idx - 1]
                next_row = df.iloc[idx + 1]
                
                prev_bitis = prev_row['Bitiş Noktası']
                next_baslangic = next_row['Başlangıç Noktası']
                
                prev_coords = find_best_match(prev_bitis, coord_dict)
                next_coords = find_best_match(next_baslangic, coord_dict)
                
                if prev_coords and next_coords:
                    km = haversine(prev_coords[1], prev_coords[0], next_coords[1], next_coords[0])
                    km_values.append(round(km, 2))
                    print(f"Satır {idx}: AYLAK SRT - {prev_bitis} -> {next_baslangic} = {round(km, 2)} km")
                else:
                    km_values.append('')
                    if not prev_coords:
                        print(f"Satır {idx}: {prev_bitis} koordinatı bulunamadı")
                    if not next_coords:
                        print(f"Satır {idx}: {next_baslangic} koordinatı bulunamadı")
            else:
                km_values.append('')
        else:
            # Normal sefer için: başlangıç noktası ile bitiş noktası arasındaki mesafe
            if pd.notna(baslangic) and pd.notna(bitis) and baslangic != '' and bitis != '':
                start_coords = find_best_match(baslangic, coord_dict)
                end_coords = find_best_match(bitis, coord_dict)
                
                if start_coords and end_coords:
                    km = haversine(start_coords[1], start_coords[0], end_coords[1], end_coords[0])
                    km_values.append(round(km, 2))
                    print(f"Satır {idx}: {baslangic} -> {bitis} = {round(km, 2)} km")
                else:
                    km_values.append('')
                    if not start_coords:
                        print(f"Satır {idx}: {baslangic} koordinatı bulunamadı")
                    if not end_coords:
                        print(f"Satır {idx}: {bitis} koordinatı bulunamadı")
            else:
                km_values.append('')
    
    # KM sütununu güncelle
    df['Sefer KM'] = km_values
    
    # Sonuçları kaydet
    df.to_csv(output_file, delimiter=';', encoding='utf-8', index=False)
    print(f"\n✓ Sonuçlar {output_file} dosyasına kaydedildi")

if __name__ == "__main__":
    input_file = "Lezita Km Ölçümü.csv"
    coord_file = "Seyir-SERTEL GRUP LOJİSTİK-Bölge Tanıtım.csv"
    output_file = "Lezita Km Ölçümü_HESAPLI.csv"
    
    calculate_km_for_file(input_file, coord_file, output_file)
