# 📁 Data Upload Guide - Kochi Metro AI System

This guide explains all the different ways you can upload data to the Kochi Metro AI Decision Support System.

## 🎯 **Quick Start - 4 Ways to Upload Data**

### **1. 🌐 Web Interface Upload (Easiest)**

**Steps:**
1. Start the system: `python start_ui.py`
2. Open: http://localhost:3000
3. Look for the **"Data Upload"** section in the left sidebar
4. **Drag & drop** your Excel files or **click to browse**
5. Files are automatically processed and uploaded

**Features:**
- ✅ Drag & drop interface
- ✅ Multiple file upload
- ✅ Progress bar
- ✅ Automatic file type detection
- ✅ Real-time feedback

### **2. 📊 API File Upload**

**Using curl:**
```bash
curl -X POST "http://localhost:8000/api/v1/data/ingest/file" \
     -H "Content-Type: multipart/form-data" \
     -F "file=@your_file.xlsx" \
     -F "file_type=maximo"
```

**Using Python:**
```python
import requests

url = "http://localhost:8000/api/v1/data/ingest/file"
files = {'file': open('your_file.xlsx', 'rb')}
data = {'file_type': 'maximo'}

response = requests.post(url, files=files, data=data)
print(response.json())
```

### **3. 📂 Local File Path Upload**

**Using curl:**
```bash
curl -X POST "http://localhost:8000/api/v1/data/ingest" \
     -H "Content-Type: application/json" \
     -d '{
       "file_type": "maximo",
       "file_path": "/path/to/your/file.xlsx"
     }'
```

**Using Python:**
```python
import requests

url = "http://localhost:8000/api/v1/data/ingest"
data = {
    "file_type": "maximo",
    "file_path": "/path/to/your/file.xlsx"
}

response = requests.post(url, json=data)
print(response.json())
```

### **4. 🎭 Demo Data (For Testing)**

**Generate sample data:**
```bash
python demo_data_generator.py
```

This creates sample data for all 25 trains with:
- Fitness certificates
- Job cards
- Branding contracts
- Mileage data
- Cleaning slots
- Stabling bays

## 📋 **Supported File Types**

The system supports these data types:

| File Type | Description | Required Columns |
|-----------|-------------|------------------|
| **maximo** | Job card data from IBM Maximo | `train_id`, `job_id`, `status`, `priority`, `created_date` |
| **fitness** | Fitness certificates | `train_id`, `certificate_type`, `issue_date`, `expiry_date`, `status` |
| **branding** | Branding/advertising contracts | `train_id`, `advertiser`, `contract_start`, `contract_end`, `target_exposure_hours` |
| **mileage** | Train mileage data | `train_id`, `current_mileage`, `last_service_mileage`, `next_service_mileage` |
| **cleaning** | Cleaning slot schedules | `slot_id`, `bay_id`, `start_time`, `end_time`, `status` |
| **stabling** | Stabling bay information | `bay_id`, `bay_type`, `position_x`, `position_y`, `distance_to_revenue_line` |

## 📄 **File Format Examples**

### **Fitness Certificates (fitness_certificates.xlsx)**
```csv
train_id,certificate_type,issue_date,expiry_date,status,issued_by,remarks
Train_01,rolling_stock,2024-01-01,2024-02-01,valid,RS_Dept,
Train_01,signalling,2024-01-15,2024-01-30,valid,Sig_Dept,
Train_01,telecom,2024-01-20,2024-01-27,valid,Tel_Dept,
```

### **Job Cards (maximo_export.xlsx)**
```csv
train_id,job_id,status,priority,created_date,due_date,description,assigned_to
Train_01,JC001,open,high,2024-01-25,2024-01-30,Brake pad replacement,John
Train_02,JC002,closed,medium,2024-01-20,2024-01-25,HVAC service,Mike
```

### **Branding Data (branding_contracts.xlsx)**
```csv
train_id,advertiser,contract_start,contract_end,target_exposure_hours,current_exposure_hours,priority
Train_01,CocaCola,2024-01-01,2024-03-31,720,480,high
Train_02,Pepsi,2024-01-01,2024-02-29,480,360,medium
```

### **Mileage Data (mileage_records.xlsx)**
```csv
train_id,current_mileage,last_service_mileage,next_service_mileage,last_updated
Train_01,125000,120000,130000,2024-01-25
Train_02,98000,95000,105000,2024-01-25
```

### **Cleaning Slots (cleaning_schedule.xlsx)**
```csv
slot_id,bay_id,start_time,end_time,assigned_train,status
CLEAN_01,BAY_01,2024-01-26 22:00,2024-01-27 02:00,Train_01,occupied
CLEAN_02,BAY_02,2024-01-26 23:00,2024-01-27 03:00,,available
```

### **Stabling Bays (stabling_bays.xlsx)**
```csv
bay_id,bay_type,position_x,position_y,distance_to_revenue_line,available,current_train
BAY_01,revenue_ready,50,30,10,false,Train_01
BAY_02,maintenance,350,50,200,true,
```

## 🔧 **File Type Detection**

The system automatically detects file types based on filename:

- **maximo**: Files containing "maximo" in the name
- **fitness**: Files containing "fitness" in the name  
- **branding**: Files containing "branding" in the name
- **mileage**: Files containing "mileage" in the name
- **cleaning**: Files containing "cleaning" in the name
- **stabling**: Files containing "stabling" in the name

**Example filenames:**
- `maximo_export_2024.xlsx` → detected as "maximo"
- `fitness_certificates.xlsx` → detected as "fitness"
- `branding_contracts.xlsx` → detected as "branding"

## 📊 **Upload Status & Monitoring**

### **Check Upload Status**
```bash
curl "http://localhost:8000/api/v1/data/status"
```

**Response:**
```json
{
  "fitness_certificates": 75,
  "job_cards": 12,
  "branding_data": 20,
  "mileage_data": 25,
  "cleaning_slots": 8,
  "stabling_bays": 30,
  "last_updated": "2024-01-25T10:30:00",
  "data_hash": "abc123..."
}
```

### **View Uploaded Data**
1. Go to http://localhost:3000
2. Check the **System Overview** section in the sidebar
3. View real-time statistics

## ⚠️ **Common Issues & Solutions**

### **Issue: "File not found"**
**Solution:** Check the file path is correct and file exists

### **Issue: "Invalid file format"**
**Solution:** Ensure your Excel file has the required columns

### **Issue: "Upload failed"**
**Solution:** Check file size (max 10MB) and file format (.xlsx, .xls, .csv)

### **Issue: "File type not detected"**
**Solution:** Rename your file to include the data type (e.g., `maximo_export.xlsx`)

## 🎯 **Best Practices**

### **File Naming**
- Use descriptive names: `maximo_export_2024_01.xlsx`
- Include date: `fitness_certificates_2024_01_25.xlsx`
- Include data type in filename for auto-detection

### **Data Quality**
- ✅ Use consistent train IDs (e.g., `Train_01`, `Train_02`)
- ✅ Use proper date formats (YYYY-MM-DD)
- ✅ Include all required columns
- ✅ Use valid status values (open, closed, valid, expired)

### **Upload Workflow**
1. **Prepare** your Excel files with correct format
2. **Test** with demo data first: `python demo_data_generator.py`
3. **Upload** using web interface for easiest experience
4. **Verify** data in the system overview
5. **Run** optimization to see results

## 🚀 **Quick Demo Setup**

**For hackathon demonstration:**

```bash
# 1. Generate demo data
python demo_data_generator.py

# 2. Start the system
python start_ui.py

# 3. Open web interface
# http://localhost:3000

# 4. Upload your own files using the drag & drop interface
# 5. Run optimization to see results
```

## 📞 **Support**

If you encounter issues:

1. **Check logs**: Look at console output when running the system
2. **Verify format**: Ensure your Excel files match the required format
3. **Test with demo data**: Use `python demo_data_generator.py` first
4. **Check API docs**: Visit http://localhost:8000/docs for API details

---

**Happy uploading! 🚇✨**

