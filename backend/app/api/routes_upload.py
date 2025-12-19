from fastapi import APIRouter, UploadFile, File
import os
import shutil
from uuid import uuid4

router = APIRouter()

UPLOAD_DIR = "data/uploads"

# ✅ Supported image formats
ALLOWED_EXTENSIONS = (
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".bmp",
    ".tiff",
    ".tif",
    ".jfif",
    ".heic"
)


@router.post("/images")
async def upload_images(files: list[UploadFile] = File(...)):
    """
    Upload one or multiple image files.
    Creates a batch directory and saves images inside it.
    """
    import time
    start_time = time.time()
    
    print("\n" + "="*60)
    print("📤 IMAGE UPLOAD STARTED")
    print("="*60)
    print(f"📁 Received {len(files)} file(s)")
    print("-"*60)

    os.makedirs(UPLOAD_DIR, exist_ok=True)

    saved_files = []
    skipped_files = []
    batch_id = str(uuid4())

    batch_dir = os.path.join(UPLOAD_DIR, batch_id)
    os.makedirs(batch_dir, exist_ok=True)
    
    print(f"📂 Created batch directory: {batch_id}")
    print(f"\n🔄 Saving files...")

    for i, file in enumerate(files, 1):
        # ✅ File type validation
        if not file.filename:
            continue

        if not file.filename.lower().endswith(ALLOWED_EXTENSIONS):
            skipped_files.append(file.filename)
            print(f"   ⚠️  [{i}/{len(files)}] Skipped (unsupported): {file.filename}")
            continue  # Skip unsupported file types

        # ✅ Extract base filename
        base_filename = os.path.basename(file.filename)
        
        # ✅ Convert to JPG for compatibility (Fixes JFIF/HEIC issues)
        try:
            from PIL import Image
            
            # Reset file pointer just in case
            file.file.seek(0)
            
            image = Image.open(file.file)
            image = image.convert("RGB")  # Convert RGBA/P to RGB
            
            # Force .jpg extension
            base_filename = os.path.splitext(base_filename)[0] + ".jpg"
            file_path = os.path.join(batch_dir, base_filename)
            
            image.save(file_path, "JPEG", quality=95)
            print(f"   ✅ [{i}/{len(files)}] Converted & Saved: {base_filename}")
            
        except Exception as e:
            print(f"   ⚠️ Conversion failed ({e}), saving original...")
            file_path = os.path.join(batch_dir, base_filename)
            file.file.seek(0)
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            print(f"   ✅ [{i}/{len(files)}] Saved (Original): {base_filename}")

        saved_files.append(file_path)

    elapsed = time.time() - start_time
    
    print("\n" + "="*60)
    print("📤 UPLOAD COMPLETE!")
    print("="*60)
    print(f"✅ Saved: {len(saved_files)} files")
    if skipped_files:
        print(f"⚠️  Skipped: {len(skipped_files)} files (unsupported format)")
    print(f"📂 Batch ID: {batch_id}")
    print(f"⏱️  Time: {elapsed:.2f}s")
    print("="*60 + "\n")

    return {
        "batch_id": batch_id,
        "files": saved_files,
        "total_uploaded": len(saved_files)
    }

