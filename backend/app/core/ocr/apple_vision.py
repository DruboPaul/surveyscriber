"""
Apple Vision Framework OCR Engine
Uses macOS Neural Engine for hardware-accelerated OCR on M1/M2 Macs.
"""

import subprocess
import json
from typing import List, Dict

from backend.app.core.ocr.validator import validate_ocr_output


class AppleVisionOCR:
    """
    OCR Engine using Apple's Vision Framework.
    Leverages the Neural Engine on Apple Silicon for fast processing.
    
    Note: Only works on macOS 10.15+
    """
    
    def __init__(self):
        """Initialize the Apple Vision OCR engine."""
        self.name = "Apple Vision"
        # Check if we're on macOS
        self._check_platform()
    
    def _check_platform(self):
        """Verify we're running on macOS."""
        import platform
        if platform.system() != "Darwin":
            raise RuntimeError(
                "Apple Vision OCR is only available on macOS. "
                "Please use PaddleOCR on other platforms."
            )
    
    def run(self, image_path: str) -> List[Dict]:
        """
        Run OCR on a single image using Vision Framework.
        
        Returns:
            [
              {
                "text": "Detected text",
                "confidence": 0.98
              },
              ...
            ]
        """
        # Try native PyObjC first (FAST)
        native_result = self._run_with_osascript(image_path)
        if native_result:
            return native_result

        # Fallback: Use Swift script via subprocess (SLOW, but robust fallback)
        # ... (Swift code generation and subprocess call)
        swift_code = f'''
import Foundation
import Vision

let imagePath = "{image_path}"
guard let image = NSImage(contentsOfFile: imagePath),
      let cgImage = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {{
    print("[]")
    exit(0)
}}

let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.usesLanguageCorrection = true
request.recognitionLanguages = ["en-US"]

let handler = VNImageRequestHandler(cgImage: cgImage, options: [:])

do {{
    try handler.perform([request])
    
    var results: [[String: Any]] = []
    
    if let observations = request.results {{
        for observation in observations {{
            if let topCandidate = observation.topCandidates(1).first {{
                results.append([
                    "text": topCandidate.string,
                    "confidence": topCandidate.confidence
                ])
            }}
        }}
    }}
    
    let jsonData = try JSONSerialization.data(withJSONObject: results, options: [])
    if let jsonString = String(data: jsonData, encoding: .utf8) {{
        print(jsonString)
    }}
}} catch {{
    print("[]")
}}
'''
        
        try:
            # Run Swift code directly
            result = subprocess.run(
                ["swift", "-e", swift_code],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            output = result.stdout.strip()
            if not output or output == "[]":
                return []
            
            parsed = json.loads(output)
            return [
                {
                    "text": item.get("text", "").strip(),
                    "confidence": round(float(item.get("confidence", 0)), 3)
                }
                for item in parsed
                if item.get("text", "").strip()
            ]
            
        except (subprocess.TimeoutExpired, json.JSONDecodeError, Exception):
            return []
    
    def _run_with_osascript(self, image_path: str) -> List[Dict]:
        """
        Fallback OCR using Python's Vision bindings via PyObjC.
        """
        try:
            import objc
            from Foundation import NSURL
            from Quartz import (
                CGImageSourceCreateWithURL,
                CGImageSourceCreateImageAtIndex
            )
            import Vision
            
            # Load image
            image_url = NSURL.fileURLWithPath_(image_path)
            image_source = CGImageSourceCreateWithURL(image_url, None)
            
            if not image_source:
                return []
            
            cg_image = CGImageSourceCreateImageAtIndex(image_source, 0, None)
            
            if not cg_image:
                return []
            
            # Create text recognition request
            results_list = []
            
            def completion_handler(request, error):
                if error:
                    return
                observations = request.results()
                if observations:
                    for obs in observations:
                        candidates = obs.topCandidates_(1)
                        if candidates:
                            candidate = candidates[0]
                            results_list.append({
                                "text": str(candidate.string()).strip(),
                                "confidence": round(float(candidate.confidence()), 3)
                            })
            
            request = Vision.VNRecognizeTextRequest.alloc().initWithCompletionHandler_(
                completion_handler
            )
            request.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
            request.setUsesLanguageCorrection_(True)
            
            # Perform request
            handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(
                cg_image, None
            )
            success, error = handler.performRequests_error_([request], None)
            
            return results_list
            
        except ImportError:
            # PyObjC not installed, return empty
            print("⚠️ PyObjC not installed. Install with: pip install pyobjc-framework-Vision pyobjc-framework-Quartz")
            return []
        except Exception as e:
            print(f"⚠️ Apple Vision error: {e}")
            return []
    
    def get_text(self, image_path: str) -> str:
        """
        Get VALIDATED OCR text as a single string.
        Applies confidence-based rejection rules.
        
        Returns:
            Multiline OCR text (safe for OpenAI)
        """
        raw_lines = self.run(image_path)
        
        # Apply validation
        valid_lines = validate_ocr_output(raw_lines)
        
        if not valid_lines:
            return ""
        
        return "\n".join(line["text"] for line in valid_lines)
