from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
import os
import uuid
import platform

from backend.app.core.ocr.paddle_ocr import PaddleOCREngine
from backend.app.core.ocr.google_vision import GoogleVisionOCR, GOOGLE_VISION_AVAILABLE
from backend.app.core.ocr.azure_ocr import AzureOCR, AZURE_VISION_AVAILABLE
from backend.app.core.ai.extractor import extract
from backend.app.services.storage.local_excel import save_excel, save_csv
from backend.app.api.routes_settings import load_settings

# Apple Vision OCR (macOS only)
APPLE_VISION_AVAILABLE = platform.system() == "Darwin"
if APPLE_VISION_AVAILABLE:
    try:
        from backend.app.core.ocr.apple_vision import AppleVisionOCR
    except ImportError:
        APPLE_VISION_AVAILABLE = False

# 🔹 PostgreSQL services
from backend.app.services.storage.postgres import (
    create_batch,
    save_document
)

# Note: Using FastAPI BackgroundTasks instead of Celery for simpler deployment

router = APIRouter(tags=["Extract"])

# Initialize local OCR engines (lazy load cloud providers)
ocr_engines = {
    "paddle": PaddleOCREngine(),
    "apple": None,  # Lazy load - macOS only
    "google": None, # Lazy load - requires API key
    "azure": None   # Lazy load - requires API key + endpoint
}


def get_ocr_engine(engine_name: str = None, settings: dict = None):
    """
    Get the specified OCR engine, loading from settings if not specified.
    Supports: paddle, apple, google, azure
    """
    # Load settings if not provided
    if settings is None:
        settings = load_settings()
    
    # Use settings OCR provider if not explicitly specified
    if engine_name is None:
        engine_name = settings.get("ocr_provider", "paddle")
    
    if engine_name == "apple":
        if not APPLE_VISION_AVAILABLE:
            print("⚠️ Apple Vision OCR is only available on macOS, falling back to PaddleOCR")
            return ocr_engines["paddle"]
        
        try:
            # Create Apple Vision instance (no API key needed)
            if ocr_engines["apple"] is None:
                ocr_engines["apple"] = AppleVisionOCR()
            print("🍎 Apple Vision OCR initialized (Neural Engine accelerated)")
            return ocr_engines["apple"]
        except Exception as e:
            print(f"⚠️ Apple Vision initialization failed: {e}")
            return ocr_engines["paddle"]
    
    elif engine_name == "google":
        if not GOOGLE_VISION_AVAILABLE:
            print("⚠️ Google Vision SDK not installed, falling back to PaddleOCR")
            return ocr_engines["paddle"]
        
        api_key = settings.get("google_vision_key", "")
        if not api_key:
            print("⚠️ Google Vision API key not configured, falling back to PaddleOCR")
            return ocr_engines["paddle"]
        
        try:
            # Create fresh instance with current API key
            engine = GoogleVisionOCR(api_key=api_key)
            print("☁️ Google Vision OCR initialized")
            return engine
        except Exception as e:
            print(f"⚠️ Google Vision initialization failed: {e}")
            return ocr_engines["paddle"]
    
    elif engine_name == "azure":
        if not AZURE_VISION_AVAILABLE:
            print("⚠️ Azure Vision SDK not installed, falling back to PaddleOCR")
            return ocr_engines["paddle"]
        
        api_key = settings.get("azure_ocr_key", "")
        endpoint = settings.get("azure_ocr_endpoint", "")
        if not api_key or not endpoint:
            print("⚠️ Azure OCR credentials not configured, falling back to PaddleOCR")
            return ocr_engines["paddle"]
        
        try:
            engine = AzureOCR(api_key=api_key, endpoint=endpoint)
            print("🔷 Azure Computer Vision OCR initialized")
            return engine
        except Exception as e:
            print(f"⚠️ Azure OCR initialization failed: {e}")
            return ocr_engines["paddle"]
    
    # Default to PaddleOCR
    return ocr_engines["paddle"]



class ExtractBatchRequest(BaseModel):
    batch_id: str
    schema: dict
    custom_filename: Optional[str] = None
    ocr_engine: Optional[str] = "paddle"  # "paddle", "google", or "azure"


class ExtractAsyncRequest(BaseModel):
    batch_id: str
    schema: dict
    custom_filename: Optional[str] = None
    ocr_engine: Optional[str] = "paddle"  # "paddle", "google", or "azure"


# ==========================================
# 🔄 ASYNC ENDPOINT (Background Processing)
# ==========================================
from fastapi import BackgroundTasks
import json
import time

# In-memory job store (Global dictionary)
JOBS = {}


def get_job_progress(job_id: str) -> dict:
    """Get job progress from in-memory store."""
    return JOBS.get(job_id, {"job_id": job_id, "status": "not_found"})


def update_job_progress(job_id: str, processed: int, total: int, status: str = "processing", **extra):
    """Update job progress in in-memory store."""
    progress_data = {
        "job_id": job_id,
        "processed": processed,
        "total": total,
        "percentage": round((processed / total) * 100, 1) if total > 0 else 0,
        "status": status,
        **extra
    }
    JOBS[job_id] = progress_data
    return progress_data


def process_batch_background(job_id: str, batch_id: str, schema: dict, custom_filename: str = None):
    """
    Background task that processes images and updates Redis with progress.
    This runs in a thread, allowing the endpoint to return immediately.
    """
    import time as time_module
    start_time = time_module.time()
    
    batch_dir = os.path.join("data/uploads", batch_id)
    files = [f for f in os.listdir(batch_dir) if os.path.isfile(os.path.join(batch_dir, f))]
    total = len(files)
    
    print(f"\n🚀 [BACKGROUND JOB] Starting: {job_id}")
    print(f"   Batch: {batch_id}, Images: {total}")
    
    # Update status to processing
    update_job_progress(job_id, 0, total, "processing")
    
    # Load settings
    settings = load_settings()
    
    results = []
    
    for i, filename in enumerate(files, 1):
        image_path = os.path.join(batch_dir, filename)
        
        print(f"\n📄 [{i}/{total}] Processing: {filename}")
        
        # OCR
        engine = get_ocr_engine(settings=settings)
        ocr_text = engine.get_text(image_path)
        
        if not ocr_text.strip():
            print(f"   ⚠️ Empty OCR - skipping")
            update_job_progress(job_id, i, total, "processing")
            continue
        
        # AI Extraction
        try:
            extracted = extract(
                text=ocr_text,
                schema=schema,
                api_key=settings.get("ai_api_key") or settings.get("openai_api_key"),
                provider=settings.get("ai_provider", "openai"),
                custom_endpoint=settings.get("custom_endpoint"),
                custom_model=settings.get("custom_model")
            )
            extracted["source_file"] = filename
            results.append(extracted)
            print(f"   ✅ Extracted: {extracted}")
        except Exception as e:
            error_msg = str(e).lower()
            print(f"   ❌ Extraction failed: {e}")
            # Categorize errors for better frontend messaging
            if "401" in str(e) or "unauthorized" in error_msg or "invalid api key" in error_msg:
                update_job_progress(job_id, i, total, "error:invalid_key", error_message="API key is invalid. Check Settings.")
                return
            elif "429" in str(e) or "rate" in error_msg:
                update_job_progress(job_id, i, total, "error:rate_limit", error_message="Rate limit exceeded. Wait and retry.")
                return
            elif "quota" in error_msg or "insufficient" in error_msg or "billing" in error_msg or "credit" in error_msg:
                update_job_progress(job_id, i, total, "error:insufficient_credits", error_message="API credits exhausted. Add credits to your account.")
                return
        
        # Update progress
        update_job_progress(job_id, i, total, "processing")
    
    # Save Excel & CSV
    if results:
        excel_path = save_excel(results, custom_filename)
        csv_path = save_csv(results, custom_filename)
        
        total_time = time_module.time() - start_time
        print(f"\n🎉 [BACKGROUND JOB] Complete!")
        print(f"   Records: {len(results)}, Time: {total_time:.1f}s")
        print(f"   Excel: {excel_path}")
        print(f"   CSV: {csv_path}")
        
        # Mark as complete with file paths
        update_job_progress(
            job_id, total, total, "completed",
            batch_id=batch_id,
            rows=len(results),
            excel_path=excel_path,
            csv_path=csv_path
        )
    else:
        update_job_progress(job_id, total, total, "error:no_valid_data", error_message="No text could be extracted from the images.")


@router.post("/batch/async")
def extract_batch_async(payload: ExtractAsyncRequest, background_tasks: BackgroundTasks):
    """
    Start batch processing in background.
    Returns job_id immediately for progress tracking via polling.
    
    Use GET /batch/status/{job_id} to check progress.
    """
    batch_dir = os.path.join("data/uploads", payload.batch_id)
    
    if not os.path.exists(batch_dir):
        raise HTTPException(status_code=404, detail="Batch not found")
    
    files = [
        f for f in os.listdir(batch_dir)
        if os.path.isfile(os.path.join(batch_dir, f))
    ]
    
    if not files:
        raise HTTPException(status_code=400, detail="No images found in batch")
    
    # Generate unique job ID
    job_id = str(uuid.uuid4())
    
    # Initialize progress in Redis
    update_job_progress(job_id, 0, len(files), "queued")
    
    # Start background processing (runs in thread, non-blocking)
    background_tasks.add_task(
        process_batch_background,
        job_id=job_id,
        batch_id=payload.batch_id,
        schema=payload.schema,
        custom_filename=payload.custom_filename
    )
    
    return {
        "job_id": job_id,
        "batch_id": payload.batch_id,
        "total_images": len(files),
        "status": "queued",
        "message": "Job started. Use /batch/status/{job_id} to check progress."
    }


@router.get("/batch/status/{job_id}")
def get_batch_status(job_id: str):
    """
    Get progress and status of a batch processing job.
    
    Returns:
    - status: queued | processing | completed | error:*
    - processed: number of images processed
    - total: total number of images
    - percentage: completion percentage
    - excel_path / csv_path: (only when completed)
    """
    progress = get_job_progress(job_id)
    
    if progress.get("status") == "not_found":
        raise HTTPException(
            status_code=404, 
            detail="Job not found. It may have expired or doesn't exist."
        )
    
    return progress


# ==========================================
# ⚡ SYNC ENDPOINT (Original - for small batches)
# ==========================================
@router.post("/batch")
def extract_batch(payload: ExtractBatchRequest):
    """
    Synchronous batch processing (original behavior).
    Best for small batches (< 50 images).
    
    For large batches, use POST /batch/async instead.
    """
    import time
    start_time = time.time()
    
    print("\n" + "="*60)
    print("🚀 EXTRACTION STARTED")
    print("="*60)
    print(f"📂 Batch ID: {payload.batch_id}")
    print(f"📋 Schema fields: {list(payload.schema.keys())}")
    print(f"📝 Custom filename: {payload.custom_filename or 'auto-generated'}")
    print("="*60 + "\n")

    batch_dir = os.path.join("data/uploads", payload.batch_id)

    if not os.path.exists(batch_dir):
        print("❌ ERROR: Batch directory not found!")
        raise HTTPException(status_code=404, detail="Batch not found")

    files = [
        f for f in os.listdir(batch_dir)
        if os.path.isfile(os.path.join(batch_dir, f))
    ]

    if not files:
        print("❌ ERROR: No images found in batch!")
        raise HTTPException(status_code=400, detail="No images found in batch")

    print(f"📸 Found {len(files)} images to process")
    print("-"*60)

    # 1️⃣ Create batch record in PostgreSQL
    print("\n💾 [STEP 1/5] Creating database batch record...")
    try:
        create_batch(
            batch_id=payload.batch_id,
            total_files=len(files)
        )
        print("✅ Database batch record created")
    except Exception as e:
        print(f"⚠️  Database warning: {e}")

    # Load user settings for OCR and AI
    settings = load_settings()
    ocr_provider = settings.get("ocr_provider", "paddle")
    ai_provider = settings.get("ai_provider", "openai")
    print(f"\n⚙️  Settings loaded:")
    print(f"   • OCR Engine: {ocr_provider}")
    print(f"   • AI Provider: {ai_provider}")
    print("-"*60)

    results = []
    
    print("\n🔍 [STEP 2/5] Starting OCR + AI Extraction...\n")

    for i, filename in enumerate(files, 1):
        image_path = os.path.join(batch_dir, filename)
        img_start = time.time()

        # Progress header
        print(f"\n{'─'*50}")
        print(f"📄 Image {i}/{len(files)}: {filename}")
        print(f"{'─'*50}")

        # 2️⃣ OCR
        print(f"   🔤 OCR ({ocr_provider}) starting...")
        selected_engine = get_ocr_engine(payload.ocr_engine, settings)
        ocr_text = selected_engine.get_text(image_path)
        ocr_time = time.time() - img_start
        
        if not ocr_text.strip():
            print(f"   ⚠️  OCR returned empty text - SKIPPING")
            continue
        
        text_preview = ocr_text[:80].replace('\n', ' ') + ('...' if len(ocr_text) > 80 else '')
        print(f"   ✅ OCR complete ({ocr_time:.2f}s) - {len(ocr_text)} chars")
        print(f"   📝 Text preview: \"{text_preview}\"")

        # 3️⃣ AI Extraction
        print(f"   🤖 AI extraction ({ai_provider}) starting...")
        ai_start = time.time()
        try:
            extracted = extract(
                text=ocr_text,
                schema=payload.schema,
                api_key=settings.get("ai_api_key") or settings.get("openai_api_key") or None,
                provider=settings.get("ai_provider", "openai"),
                custom_endpoint=settings.get("custom_endpoint"),
                custom_model=settings.get("custom_model")
            )
            ai_time = time.time() - ai_start
            print(f"   ✅ AI extraction complete ({ai_time:.2f}s)")
            print(f"   📊 Extracted: {extracted}")
        except Exception as e:
            print(f"   ❌ AI extraction failed: {e}")
            continue

        extracted["source_file"] = filename

        # 4️⃣ Save to PostgreSQL
        print(f"   💾 Saving to database...")
        try:
            save_document(
                batch_id=payload.batch_id,
                filename=filename,
                extracted=extracted
            )
            print(f"   ✅ Saved to database")
        except Exception as e:
            print(f"   ⚠️  Database save warning: {e}")

        results.append(extracted)
        
        total_img_time = time.time() - img_start
        print(f"   ⏱️  Total time for this image: {total_img_time:.2f}s")
        print(f"   📈 Progress: {i}/{len(files)} ({int(i/len(files)*100)}%)")

    print("\n" + "="*60)
    
    if not results:
        print("❌ EXTRACTION FAILED: No valid data extracted from batch")
        raise HTTPException(
            status_code=400,
            detail="No valid data extracted from batch"
        )

    # 5️⃣ Save Excel & CSV
    print(f"\n📊 [STEP 3/5] Generating Excel file...")
    excel_path = save_excel(results, payload.custom_filename)
    print(f"✅ Excel saved: {excel_path}")
    
    print(f"\n📄 [STEP 4/5] Generating CSV file...")
    csv_path = save_csv(results, payload.custom_filename)
    print(f"✅ CSV saved: {csv_path}")

    total_time = time.time() - start_time
    
    print("\n" + "="*60)
    print("🎉 EXTRACTION COMPLETE!")
    print("="*60)
    print(f"📊 Total records extracted: {len(results)}")
    print(f"⏱️  Total processing time: {total_time:.2f}s")
    print(f"📁 Excel: {excel_path}")
    print(f"📁 CSV: {csv_path}")
    print("="*60 + "\n")

    return {
        "batch_id": payload.batch_id,
        "rows": len(results),
        "excel_path": excel_path,
        "csv_path": csv_path
    }

