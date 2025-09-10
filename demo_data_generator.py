"""
Demo Data Generator for Kochi Metro AI Decision Support System
Generates sample data for demonstration purposes
"""
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

def generate_fitness_certificates():
    """Generate sample fitness certificate data"""
    certificates = []
    certificate_types = ['rolling_stock', 'signalling', 'telecom']
    
    for train_id in range(1, 26):  # 25 trains
        for cert_type in certificate_types:
            # Random expiry date between 1-90 days from now
            expiry_days = random.randint(1, 90)
            expiry_date = datetime.now() + timedelta(days=expiry_days)
            
            certificate = {
                'train_id': f'Train_{train_id:02d}',
                'certificate_type': cert_type,
                'issue_date': (datetime.now() - timedelta(days=random.randint(1, 30))).isoformat(),
                'expiry_date': expiry_date.isoformat(),
                'status': 'valid' if expiry_date > datetime.now() else 'expired',
                'issuing_authority': f'Authority_{cert_type.upper()}',
                'certificate_number': f'{cert_type.upper()}_{train_id:03d}_{random.randint(1000, 9999)}'
            }
            certificates.append(certificate)
    
    return certificates

def generate_job_cards():
    """Generate sample job card data"""
    job_cards = []
    job_types = ['bogie_inspection', 'brake_pad_replacement', 'hvac_service', 'general_maintenance']
    statuses = ['open', 'in_progress', 'closed', 'pending_parts']
    
    for train_id in range(1, 26):
        # Some trains have open job cards
        if random.random() < 0.3:  # 30% chance
            job_card = {
                'job_id': f'JOB_{train_id:03d}_{random.randint(1000, 9999)}',
                'train_id': f'Train_{train_id:02d}',
                'job_type': random.choice(job_types),
                'status': random.choice(statuses),
                'priority': random.choice(['high', 'medium', 'low']),
                'created_date': (datetime.now() - timedelta(days=random.randint(1, 30))).isoformat(),
                'due_date': (datetime.now() + timedelta(days=random.randint(1, 14))).isoformat(),
                'estimated_hours': random.randint(2, 24),
                'assigned_technician': f'Tech_{random.randint(1, 10):02d}',
                'description': f'{random.choice(job_types).replace("_", " ").title()} for {f"Train_{train_id:02d}"}'
            }
            job_cards.append(job_card)
    
    return job_cards

def generate_branding_data():
    """Generate sample branding data"""
    branding_data = []
    brands = ['BrandX', 'TechCorp', 'MetroAds', 'CityBrand', 'TransitMedia']
    
    for train_id in range(1, 26):
        if random.random() < 0.8:  # 80% chance of having branding
            brand = random.choice(brands)
            target_hours = random.randint(500, 1000)
            current_hours = random.randint(0, target_hours)
            
            branding = {
                'train_id': f'Train_{train_id:02d}',
                'brand_name': brand,
                'contract_id': f'BRAND_{brand.upper()}_{train_id:03d}',
                'target_exposure_hours': target_hours,
                'current_exposure_hours': current_hours,
                'priority': random.choice(['high', 'medium', 'low']),
                'contract_start': (datetime.now() - timedelta(days=random.randint(30, 365))).isoformat(),
                'contract_end': (datetime.now() + timedelta(days=random.randint(30, 365))).isoformat(),
                'monthly_target': target_hours // 12,
                'current_month_hours': random.randint(0, target_hours // 12)
            }
            branding_data.append(branding)
    
    return branding_data

def generate_mileage_data():
    """Generate sample mileage data"""
    mileage_data = []
    
    for train_id in range(1, 26):
        # Base mileage varies by train age
        base_mileage = random.randint(50000, 200000)
        current_mileage = base_mileage + random.randint(0, 50000)
        
        mileage = {
            'train_id': f'Train_{train_id:02d}',
            'current_mileage': current_mileage,
            'last_service_mileage': current_mileage - random.randint(1000, 10000),
            'next_service_due': current_mileage + random.randint(5000, 15000),
            'average_daily_mileage': random.randint(200, 500),
            'total_service_cycles': random.randint(5, 20),
            'last_odometer_reading': current_mileage,
            'reading_date': datetime.now().isoformat()
        }
        mileage_data.append(mileage)
    
    return mileage_data

def generate_cleaning_slots():
    """Generate sample cleaning slot data"""
    cleaning_slots = []
    slot_types = ['deep_clean', 'regular_clean', 'sanitization', 'inspection_clean']
    
    for slot_id in range(1, 9):  # 8 cleaning slots
        slot = {
            'slot_id': f'CLEAN_{slot_id:02d}',
            'slot_type': random.choice(slot_types),
            'status': random.choice(['available', 'occupied', 'maintenance']),
            'duration_hours': random.choice([2, 4, 6, 8]),
            'assigned_train': f'Train_{random.randint(1, 25):02d}' if random.random() < 0.3 else None,
            'scheduled_start': (datetime.now() + timedelta(hours=random.randint(1, 12))).isoformat(),
            'scheduled_end': (datetime.now() + timedelta(hours=random.randint(13, 24))).isoformat(),
            'cleaning_crew': f'Crew_{random.randint(1, 5):02d}',
            'special_requirements': random.choice(['none', 'sanitization', 'deep_clean', 'inspection']) if random.random() < 0.2 else 'none'
        }
        cleaning_slots.append(slot)
    
    return cleaning_slots

def generate_stabling_bays():
    """Generate sample stabling bay data"""
    stabling_bays = []
    bay_types = ['revenue_ready', 'maintenance', 'cleaning', 'inspection']
    
    for bay_id in range(1, 31):  # 30 stabling bays
        bay_type = random.choice(bay_types)
        bay = {
            'bay_id': f'BAY_{bay_id:02d}',
            'bay_type': bay_type,
            'position_x': random.randint(20, 400),
            'position_y': random.randint(20, 300),
            'distance_to_revenue_line': random.randint(10, 200),
            'available': random.choice([True, False]),
            'current_train': f'Train_{random.randint(1, 25):02d}' if random.random() < 0.7 else None,
            'capacity': 1,
            'power_available': random.choice([True, False]),
            'water_available': random.choice([True, False]),
            'last_cleaned': (datetime.now() - timedelta(days=random.randint(1, 7))).isoformat(),
            'next_inspection_due': (datetime.now() + timedelta(days=random.randint(1, 30))).isoformat()
        }
        stabling_bays.append(bay)
    
    return stabling_bays

def generate_demo_data():
    """Generate complete demo dataset"""
    print("🎭 Generating demo data for Kochi Metro AI...")
    
    data = {
        'fitness_certificates': generate_fitness_certificates(),
        'job_cards': generate_job_cards(),
        'branding_data': generate_branding_data(),
        'mileage_data': generate_mileage_data(),
        'cleaning_slots': generate_cleaning_slots(),
        'stabling_bays': generate_stabling_bays(),
        'generated_at': datetime.now().isoformat(),
        'total_trains': 25,
        'data_version': '1.0.0'
    }
    
    # Create data directory if it doesn't exist
    Path('data').mkdir(exist_ok=True)
    
    # Save to JSON file
    with open('data/demo_data.json', 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"✅ Generated demo data:")
    print(f"   📋 Fitness Certificates: {len(data['fitness_certificates'])}")
    print(f"   🔧 Job Cards: {len(data['job_cards'])}")
    print(f"   🏷️  Branding Contracts: {len(data['branding_data'])}")
    print(f"   📊 Mileage Records: {len(data['mileage_data'])}")
    print(f"   🧽 Cleaning Slots: {len(data['cleaning_slots'])}")
    print(f"   🚉 Stabling Bays: {len(data['stabling_bays'])}")
    print(f"   💾 Saved to: data/demo_data.json")
    
    return data

def main():
    """Main entry point"""
    print("🚇 Kochi Metro AI - Demo Data Generator")
    print("=" * 50)
    
    try:
        data = generate_demo_data()
        print("\n🎉 Demo data generation complete!")
        print("\n📝 Next steps:")
        print("   1. Run: python start_ui.py")
        print("   2. Open: http://localhost:3000")
        print("   3. Explore the interactive features!")
        
    except Exception as e:
        print(f"❌ Error generating demo data: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
