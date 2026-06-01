import requests
import pandas as pd
import time
import random
from datetime import datetime
import json

class AWSCrawler:
    def __init__(self):
        self.base_url = "https://pricing.us-east-1.amazonaws.com"
        
    def crawl_aws_data(self, output_file="aws_data.csv", max_regions=5, max_products_per_region=200):
        """Crawl du lieu AWS voi gioi han lon hon"""
        print("Bat dau crawl du lieu AWS...")
        print(f"Gioi han: {max_regions} regions, toi da {max_products_per_region} products moi region")
        
        try:
            # 1. Lay regions co gioi han
            print("Dang lay danh sach regions...")
            regions = self._get_all_regions()
            
            if not regions:
                print("Khong lay duoc regions")
                return None
            
            # Gioi han so regions - tang len
            limited_regions = list(regions.values())[:max_regions] if isinstance(regions, dict) else []
            region_codes = [r['regionCode'] for r in limited_regions]
            print(f"Se crawl {len(limited_regions)} regions: {region_codes}")
            
            # 2. Crawl tung region co gioi han
            all_data = []
            for i, region in enumerate(limited_regions):
                print(f"Dang crawl region {i+1}/{len(limited_regions)}: {region['regionCode']}")
                
                region_data = self._crawl_region(region, max_products_per_region)
                if region_data:
                    all_data.extend(region_data)
                    print(f"   {region['regionCode']}: {len(region_data)} products")
                
                # Sleep 2-4 giay (giam thoi gian sleep de nhanh hon)
                if i < len(limited_regions) - 1:  # Khong sleep sau region cuoi
                    sleep_time = random.uniform(2, 4)
                    print(f"   Sleep {sleep_time:.1f} giay...")
                    time.sleep(sleep_time)
            
            # 3. Luu du lieu
            if all_data:
                df = pd.DataFrame(all_data)
                df.to_csv(output_file, index=False, encoding='utf-8')
                
                print(f"Hoan thanh! Da crawl duoc {len(df)} products")
                print(f"File: {output_file}")
                
                self._print_stats(df)
                return df
            else:
                print("Khong co du lieu nao duoc crawl")
                return None
                
        except Exception as e:
            print(f"Loi: {e}")
            import traceback
            print(f"Chi tiet loi: {traceback.format_exc()}")
            return None

    def _get_all_regions(self):
        """Lay tat ca regions tu AWS"""
        try:
            url = f"{self.base_url}/offers/v1.0/aws/AmazonEC2/current/region_index.json"
            response = requests.get(url, timeout=30)
            data = response.json()
            
            if 'regions' in data and isinstance(data['regions'], dict):
                print(f"Tim thay {len(data['regions'])} regions trong response")
                return data['regions']
            else:
                print("Khong tim thay regions dictionary trong response")
                return {}
                
        except Exception as e:
            print(f"Loi lay regions: {e}")
            return {}

    def _crawl_region(self, region, max_products):
        """Crawl du lieu cua mot region co gioi han so products"""
        try:
            if 'currentVersionUrl' not in region:
                print(f"   Region {region.get('regionCode', 'unknown')} khong co currentVersionUrl")
                return []
                
            region_url = f"{self.base_url}{region['currentVersionUrl']}"
            response = requests.get(region_url, timeout=90)  # Tang timeout
            region_data = response.json()
            
            return self._extract_limited_products(region_data, region['regionCode'], max_products)
            
        except Exception as e:
            print(f"   Loi crawl region {region.get('regionCode', 'unknown')}: {e}")
            return []

    def _extract_limited_products(self, region_data, region_code, max_products):
        """Trich xuat products co gioi han so luong"""
        products_data = []
        
        products = region_data.get('products', {})
        if not isinstance(products, dict):
            print(f"   Products khong phai dictionary trong region {region_code}")
            return []
            
        terms = region_data.get('terms', {})
        
        print(f"   Dang xu ly {len(products)} products (gioi han {max_products})...")
        
        product_count = 0
        for product_id, product in products.items():
            if product_count >= max_products:
                break
                
            # LOC BOT: Chi lay EC2 instances de co nhieu du lieu hon
            if self._is_ec2_instance(product):
                product_info = self._extract_product_info(product_id, product, terms, region_code)
                if product_info:
                    products_data.extend(product_info)
                    product_count += 1
                    
                    if product_count % 50 == 0:  # Hien thi progress moi 50 products
                        print(f"   Da xu ly {product_count}/{max_products} EC2 instances...")
        
        print(f"   Region {region_code}: Tim thay {product_count} EC2 instances")
        return products_data

    def _is_ec2_instance(self, product):
        """Kiem tra co phai EC2 instance khong"""
        try:
            product_family = product.get('productFamily', '')
            attributes = product.get('attributes', {})
            instance_type = attributes.get('instanceType', '')
            
            # Chi lay EC2 Compute instances
            if product_family == 'Compute Instance' and instance_type:
                return True
            return False
        except:
            return False

    def _extract_product_info(self, product_id, product, terms, region_code):
        """Trich xuat thong tin product"""
        try:
            attributes = product.get('attributes', {})
            
            all_prices = self._extract_all_prices(product_id, terms)
            
            if not all_prices:
                all_prices = [{
                    'price_type': 'NoPrice', 
                    'price_per_unit': 0, 
                    'currency': 'USD', 
                    'unit': 'N/A', 
                    'description': 'No pricing information'
                }]
            
            products_info = []
            for price_info in all_prices:
                product_data = {
                    'provider': 'AWS',
                    'service_code': attributes.get('servicecode', ''),
                    'product_family': product.get('productFamily', ''),
                    'product_id': product_id,
                    'instance_type': attributes.get('instanceType', ''),
                    'region': region_code,
                    
                    'price_per_unit': price_info['price_per_unit'],
                    'currency': price_info['currency'],
                    'unit': price_info['unit'],
                    'price_type': price_info['price_type'],
                    'product_description': price_info['description'],
                    
                    'vcpu': attributes.get('vcpu', ''),
                    'memory': attributes.get('memory', ''),
                    'storage': attributes.get('storage', ''),
                    'network_performance': attributes.get('networkPerformance', ''),
                    
                    'operating_system': attributes.get('operatingSystem', ''),
                    'pre_installed_sw': attributes.get('preInstalledSw', ''),
                    'license_model': attributes.get('licenseModel', ''),
                    
                    'tenancy': attributes.get('tenancy', ''),
                    'capacity_status': attributes.get('capacitystatus', ''),
                    
                    'crawl_timestamp': datetime.now().isoformat(),
                    'crawl_date': datetime.now().strftime('%Y-%m-%d'),
                    
                    'raw_attributes': json.dumps(attributes)
                }
                
                products_info.append(product_data)
            
            return products_info
            
        except Exception as e:
            print(f"      Loi extract product {product_id}: {e}")
            return None

    def _extract_all_prices(self, product_id, terms):
        """Trich xuat cac loai gia"""
        all_prices = []
        
        # OnDemand prices
        if 'OnDemand' in terms and product_id in terms['OnDemand']:
            for term_id, term_details in terms['OnDemand'][product_id].items():
                for dim_id, dim_details in term_details.get('priceDimensions', {}).items():
                    price_info = self._parse_price_dimension(dim_details, 'OnDemand')
                    if price_info:
                        all_prices.append(price_info)
        
        # Reserved prices  
        if 'Reserved' in terms and product_id in terms['Reserved']:
            for term_id, term_details in terms['Reserved'][product_id].items():
                for dim_id, dim_details in term_details.get('priceDimensions', {}).items():
                    price_info = self._parse_price_dimension(dim_details, 'Reserved')
                    if price_info:
                        all_prices.append(price_info)
        
        # Spot prices (them vao)
        if 'Spot' in terms and product_id in terms['Spot']:
            for term_id, term_details in terms['Spot'][product_id].items():
                for dim_id, dim_details in term_details.get('priceDimensions', {}).items():
                    price_info = self._parse_price_dimension(dim_details, 'Spot')
                    if price_info:
                        all_prices.append(price_info)
        
        return all_prices

    def _parse_price_dimension(self, dim_details, price_type):
        """Parse thong tin gia"""
        try:
            price_per_unit = dim_details.get('pricePerUnit', {})
            usd_price = price_per_unit.get('USD', '0')
            
            if usd_price != '0':
                return {
                    'price_per_unit': float(usd_price),
                    'currency': 'USD',
                    'unit': dim_details.get('unit', ''),
                    'description': dim_details.get('description', ''),
                    'price_type': price_type
                }
            return None
        except:
            return None

    def _print_stats(self, df):
        """In thong ke du lieu"""
        print(f"Thong ke du lieu:")
        print(f"   Tong so records: {len(df)}")
        print(f"   So regions: {df['region'].nunique()}")
        print(f"   So service codes: {df['service_code'].nunique()}")
        print(f"   So product families: {df['product_family'].nunique()}")
        print(f"   So instance types: {df['instance_type'].nunique()}")
        if 'price_per_unit' in df.columns:
            print(f"   Gia trung binh: ${df['price_per_unit'].mean():.4f}")
            print(f"   Gia cao nhat: ${df['price_per_unit'].max():.4f}")
            print(f"   Gia thap nhat: ${df['price_per_unit'].min():.4f}")

# Chay crawl voi gioi han lon hon
if __name__ == "__main__":
    crawler = AWSCrawler()
    
    print("CRAWL DU LIEU AWS - PHIEN BAN MO RONG")
    
    # Chon che do crawl
    print("Chon che do crawl:")
    print("1. Che do nhanh (3-5 phut) - 3 regions, 100 products/region")
    print("2. Che do trung binh (5-10 phut) - 5 regions, 200 products/region") 
    print("3. Che do day du (10-15 phut) - 8 regions, 300 products/region")
    
    choice = input("Nhap lua chon (1/2/3): ").strip()
    
    if choice == "1":
        max_regions = 3
        max_products = 100
        output_file = "aws_data_fast.csv"
    elif choice == "2":
        max_regions = 5
        max_products = 200
        output_file = "aws_data_medium.csv"
    elif choice == "3":
        max_regions = 8
        max_products = 300
        output_file = "aws_data_full.csv"
    else:
        print("Khong co lua chon, su dung mac dinh (che do trung binh)")
        max_regions = 5
        max_products = 200
        output_file = "aws_data_medium.csv"
    
    print(f"Bat dau crawl voi: {max_regions} regions, {max_products} products/region")
    
    df = crawler.crawl_aws_data(
        output_file=output_file,
        max_regions=max_regions,
        max_products_per_region=max_products
    )
    
    if df is not None:
        print(f"Thanh cong!")
        print(f"File: {output_file}")
        print(f"Kich thuoc: {len(df)} records")
        
        print(f"Du lieu mau (10 dong dau):")
        print(df.head(10).to_string(index=False))
        
        print(f"\nPhan phoi theo price_type:")
        print(df['price_type'].value_counts())
        
    else:
        print("That bai! Kiem tra ket noi internet.")