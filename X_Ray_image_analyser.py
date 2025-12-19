# segmentation_v2.py - Fixed version with proper image mode handling
import os
import io
import base64
from PIL import ImageEnhance
import json
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from PIL import ImageFilter
from google import genai
from google.genai import types
import logging
from configs import SYSTEM_PROMPT, MODEL_NAME, SEGMENTATION_CONFIG, ANALYSIS_CONFIG, GEMINI_API_KEY

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def parse_json_from_response_text(text: str) -> str:
    """
    Parse output text from the model and return a JSON string.

    Behavior:
      - If the full text already contains valid JSON, return the original text (string).
      - Otherwise, attempt to extract complete JSON objects and return json.dumps(list_of_objects).
      - Always returns a string (valid JSON array or object text). Never returns Python list/dict.
    """
    objects = []

    # Trim and remove markdown fences if present
    text = (text or "").strip()
    if text.startswith("```json"):
        text = text[7:]
    if text.endswith("```"):
        text = text[:-3]
    text = text.strip()

    # Try to parse the complete JSON first - but DON'T return a Python object,
    # instead return the original text so the caller can call json.loads(text).
    try:
        json.loads(text)
        return text  # return as string (valid JSON)
    except json.JSONDecodeError:
        logging.warning("Complete JSON parse failed, attempting object-by-object extraction")

    # Find all complete objects by scanning braces with string/escape awareness
    depth = 0
    in_string = False
    escape = False
    obj_start = -1

    for i, ch in enumerate(text):
        if escape:
            escape = False
            continue

        if in_string:
            if ch == '\\':
                escape = True
            elif ch == '"':
                in_string = False
        else:
            if ch == '"':
                in_string = True
            elif ch == '{':
                if depth == 0:
                    obj_start = i
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0 and obj_start != -1:
                    obj_text = text[obj_start:i+1]
                    try:
                        obj = json.loads(obj_text)
                        objects.append(obj)
                        logging.info(f"Extracted object: {obj.get('label', 'unknown')}")
                    except json.JSONDecodeError as e:
                        logging.warning(f"Failed to parse object at position {obj_start}: {e}")
                    obj_start = -1

    # Ensure we always return a JSON string. If nothing found, return empty array "[]".
    if not objects:
        return "[]"

    try:
        return json.dumps(objects, indent=2)
    except Exception as e:
        logging.error(f"Failed to dump extracted objects to JSON string: {e}")
        return "[]"


def decode_mask_png(png_b64: str):
    """Return PIL Image (L mode) or None."""
    if not png_b64:
        return None
    if png_b64.startswith("data:image/png;base64,"):
        png_b64 = png_b64[len("data:image/png;base64,"):]
    # sanitize whitespace
    png_b64 = "".join(png_b64.split())
    # pad
    pad = (-len(png_b64)) % 4
    if pad:
        png_b64 += "=" * pad
    try:
        data = base64.b64decode(png_b64)
        return Image.open(io.BytesIO(data)).convert("L")
    except Exception as e:
        logging.warning(f"Failed to decode mask: {e}")
        return None
    
def convert_box_to_pixels(box, img_w, img_h):
    """
    Convert box coordinates to pixels.
    Accepts box in normalized [0..1], 0..1000 scale, or pixel coords.
    Returns integer pixel box as (x0, y0, x1, y1).
    Input box expected as [y_min, x_min, y_max, x_max]
    """
    if not box or len(box) != 4:
        return None
    
    # Detect coordinate format
    max_val = max(box)
    min_val = min(box)
    
    if max_val <= 1.0 and min_val >= 0.0:
        # Normalized coordinates [0, 1]
        y0 = int(box[0] * img_h)
        x0 = int(box[1] * img_w)
        y1 = int(box[2] * img_h)
        x1 = int(box[3] * img_w)
    elif max_val <= 1000 and min_val >= 0:
        # 0-1000 scale
        y0 = int(box[0] / 1000.0 * img_h)
        x0 = int(box[1] / 1000.0 * img_w)
        y1 = int(box[2] / 1000.0 * img_h)
        x1 = int(box[3] / 1000.0 * img_w)
    else:
        # Pixel coordinates
        y0 = int(box[0])
        x0 = int(box[1])
        y1 = int(box[2])
        x1 = int(box[3])
    
    # Clamp to image bounds
    x0 = max(0, min(img_w - 1, x0))
    x1 = max(0, min(img_w, x1))
    y0 = max(0, min(img_h - 1, y0))
    y1 = max(0, min(img_h, y1))
    
    # Ensure min < max
    if x0 > x1:
        x0, x1 = x1, x0
    if y0 > y1:
        y0, y1 = y1, y0
    
    return x0, y0, x1, y1

def extract_segmentation_and_analysis(image_input=None):
    """Main function with improved segmentation prompt and error handling."""
    if image_input is None:
        return {"error": "Please provide an image"}
    
    output_dir = Path("segmentation_outputs")
    output_dir.mkdir(exist_ok=True)
    
    # Handle both file path and file object
    if isinstance(image_input, (str, Path)):
        image_path = Path(image_input)
        if not image_path.exists():
            logging.error(f"Image not found: {image_path}")
            return {"error": "Image not found"}
        im = Image.open(image_path)
        image_name = image_path.stem
    else:
        # File object from Flask
        im = Image.open(image_input)
        image_name = "uploaded_image"

    # Ensure consistent orientation (some X-rays might be rotated)
    img_w_temp, img_h_temp = im.size
    if img_h_temp > img_w_temp:
        logging.warning(f"Image is portrait ({img_w_temp}×{img_h_temp}), rotating to landscape")
        im = im.rotate(-90, expand=True)

    # Resize large images to max 1024
    im.thumbnail((1024, 1024), Image.Resampling.LANCZOS)

    # Convert to RGB if necessary
    if im.mode != 'RGB':
        im = im.convert('RGB')

    # Optional: Enhance contrast for better fracture visibility
    enhancer = ImageEnhance.Contrast(im)
    im = enhancer.enhance(1.5)  # Slight contrast boost
    # Sharpen edges to make fractures more visible

    im = im.filter(ImageFilter.SHARPEN)
    logging.info("Applied contrast enhancement for better fracture visibility")
    
    img_w, img_h = im.size
    logging.info(f"Image size: {img_w}x{img_h}, mode: {im.mode}")
    
    api_key = GEMINI_API_KEY
    if not api_key:
        logging.error("GEMINI_API_KEY not set")
        return {"error": "GEMINI_API_KEY not configured"}
    
    client = genai.Client(api_key=api_key)
    
    # Enhanced segmentation prompt
    seg_prompt = """
You are performing expert-level medical image segmentation and abnormality localization.
AND You are a medical imaging AI detecting fractures and bone abnormalities in X-ray images.

The provided image may be from ANY medical modality:
- MRI (T1, T2, FLAIR, DWI, ADC, SWI, contrast-enhanced, etc.)
- CT (brain, chest, abdomen, bone, angiography)
- X-ray (all anatomical regions)
- Ultrasound
- PET / PET-CT
- Fluoroscopy
- Angiogram
- Other radiologic imaging

Your goal is to detect and localize **all abnormal regions** visible in the scan.  
Abnormalities include, but are not limited to:
- Hemorrhage, edema, infarcts (ischemic or hemorrhagic), contusions  
- Masses, tumors, lesions, metastases, nodules  
- Structural asymmetry, shift, herniation, midline shift (MRI/CT brain)  
- Demyelination, white-matter disease, gliosis, encephalomalacia  
- Hydrocephalus, ventricular dilation, CSF abnormalities  
- Bone fractures, cortical disruption, lytic/sclerotic bone lesions  
- Soft-tissue swelling, ligament damage, tendon tears  
- Infections (abscess, osteomyelitis), inflammatory regions  
- Vascular abnormalities (aneurysm, stenosis, thrombosis, dissection)  
- Foreign bodies or artifacts suggestive of pathology  
- ANY region that visually deviates from normal medical anatomy for that modality

For EACH distinct abnormal region, output EXACTLY one object with fields:
  • "label" – concise medical description (3-5 words max)
      Examples:
        - “Left temporal lobe – hyperintense lesion – suspicious for glioma”
        - “Right basal ganglia – acute hemorrhage”
        - “Periventricular white matter – demyelinating plaque”
        - “Distal radius – displaced fracture”
        - “Right lung – 2 cm solid nodule”
  
  • "box_2d" – a TIGHT bounding box around ONLY the abnormal region,
        using normalized coordinates [y_min, x_min, y_max, x_max]
        in the inclusive range 0.0–1.0

  • "confidence" – numeric confidence between 0.0 and 1.0

Output format example (JSON only, no markdown): 
[ 
    { "label": "distal radius – displaced fracture – severe", 
    "box_2d": [0.42, 0.62, 0.58, 0.70], "confidence": 0.95 } 
]
MANDATORY RULES:
- Identify **EVERY** abnormal region; do NOT merge unrelated findings.
- Boxes must be **tight** and include ONLY the abnormal region, not surrounding anatomy.
- Coordinates must be normalized in the 0.0–1.0 range.
- Do NOT include “mask”.
- Do NOT output explanations or markdown.
- The output MUST be a valid JSON array with no trailing text.

If no abnormalities are detected, return: []
 
"""
    
    # Get segmentation from API
    try:
        logging.info("Requesting segmentation from Gemini API...")
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=[seg_prompt, im],
            config=types.GenerateContentConfig(
                **SEGMENTATION_CONFIG,
                thinking_config=types.ThinkingConfig(
                    thinking_budget=-1,  # Unlimited thinking for maximum accuracy
                    include_thoughts=False  # Set True to see reasoning
                )
            )
        )
        text_full = getattr(response, "text", "") or ""
        logging.info(f"Received segmentation response ({len(text_full)} chars)")
        
        
    except Exception as e:
        logging.error(f"API call failed: {e}")
        return {"error": f"API call failed: {str(e)}", "status": "error"}
    
    # Parse JSON
    json_text = parse_json_from_response_text(text_full)
    
    try:
        items = json.loads(json_text)
        if not isinstance(items, list):
            items = [items] if isinstance(items, dict) else []
        
        if len(items) == 0:
            logging.warning("⚠️ Model returned empty results - fractures may not have been detected")
            logging.warning("This could mean: 1) No fractures present, or 2) Model failed to detect them")
        else:
            logging.info(f"✓ Successfully parsed {len(items)} segmentation items")
            
    except Exception as e:
        logging.error(f"JSON parsing failed: {e}")
        logging.debug(f"JSON content: {json_text[:500]}...")  # Log first 500 chars only
        return {"error": f"JSON parsing failed: {str(e)}"}
    
    # Convert base image to RGBA for compositing
    im_rgba = im.convert("RGBA")
    
    # Create overlay
    overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    
    # Try to load a font
    try:
        font = ImageFont.truetype("arial.ttf", 14)
    except:
        font = ImageFont.load_default()
    
    for i, item in enumerate(items):
        try:
            label = item.get("label", f"fracture_{i}")
            box = item.get("box_2d")
            mask_b64 = item.get("mask", "")
            confidence = float(item.get("confidence", 1.0))
            
            if not box or len(box) != 4:
                logging.warning(f"Invalid box for item {i}: {box}")
                continue
            
            # Validate box size
            box_height = box[2] - box[0]  # y_max - y_min
            box_width = box[3] - box[1]   # x_max - x_min
            
            if box_height < 0.05 or box_width < 0.05:
                logging.warning(f"⚠️  Box {i} is too small ({box_height:.3f} × {box_width:.3f})")
                logging.warning(f"   Expanding box to minimum size...")
                # Expand box to minimum 8% in each dimension
                center_y = (box[0] + box[2]) / 2
                center_x = (box[1] + box[3]) / 2
                min_size = 0.08
                box = [
                    max(0.0, center_y - min_size/2),
                    max(0.0, center_x - min_size/2),
                    min(1.0, center_y + min_size/2),
                    min(1.0, center_x + min_size/2)
                ]
                logging.info(f"   Expanded to: {box}")
            
            coords = convert_box_to_pixels(box, img_w, img_h)
            if not coords:
                continue
            
            x0, y0, x1, y1 = coords
            
            logging.info(f"Item {i}: {label}")
            logging.info(f"  Box: {box} -> pixels: ({x0},{y0}) to ({x1},{y1})")
            logging.info(f"  Confidence: {confidence:.2f}")
            
            # Apply mask if available
            mask_applied = False
            if mask_b64:
                try:
                    # Extract base64 data
                    if "base64," in mask_b64:
                        b64 = mask_b64.split("base64,", 1)[1]
                    else:
                        b64 = mask_b64
                    
                    # Clean and decode
                    b64 = "".join(b64.split())
                    pad = (-len(b64)) % 4
                    if pad:
                        b64 += "=" * pad
                    
                    decoded = base64.b64decode(b64)
                    mask_img = Image.open(io.BytesIO(decoded)).convert("L")
                    mask_img = mask_img.resize((x1 - x0, y1 - y0), Image.Resampling.BILINEAR)
                    
                    # Apply threshold
                    mask_arr = mask_img.point(lambda p: 255 if p > 128 else 0)
                    
                    # Create colored overlay
                    color_alpha = int(180 * confidence)
                    colored = Image.new("RGBA", (x1 - x0, y1 - y0), (255, 0, 0, color_alpha))
                    
                    # Paste using mask
                    overlay.paste(colored, (x0, y0), mask_arr)
                    mask_applied = True
                    logging.info(f"  Successfully applied mask")
                    
                except Exception as mask_err:
                    logging.warning(f"  Mask decode failed: {mask_err}")
            
            # Fallback: draw filled box
            if not mask_applied:
                color_alpha = int(120 * confidence)
                fill_color = (255, 0, 0, color_alpha)
                draw.rectangle([x0, y0, x1, y1], fill=fill_color)
                logging.info(f"  Using filled box (no mask)")
            
            # Draw border
            border_color = (255, 255, 255, 255)
            draw.rectangle([x0, y0, x1, y1], outline=border_color, width=3)
            
            # Draw label with background
            label_text = f"{label} ({confidence:.0%})"
            if len(label_text) > 50:
                label_text = label_text[:47] + "..."
            
            # Calculate text size
            bbox = draw.textbbox((0, 0), label_text, font=font)
            text_w = bbox[2] - bbox[0]
            text_h = bbox[3] - bbox[1]
            
            # Position label
            label_y = y0 - text_h - 6
            if label_y < 0:
                label_y = y1 + 4
            
            # Draw background
            draw.rectangle(
                [x0, label_y - 2, x0 + text_w + 8, label_y + text_h + 2],
                fill=(0, 0, 0, 200)
            )
            
            # Draw text
            draw.text((x0 + 4, label_y), label_text, fill=(255, 255, 255, 255), font=font)
            
            logging.info(f"  Successfully processed item {i}")
            
        except Exception as e:
            logging.error(f"Error processing item {i}: {e}", exc_info=True)
            continue
    
    # Composite images (both must be RGBA)
    composite = Image.alpha_composite(im_rgba, overlay)
    
    # Composite images (both must be RGBA)
    composite = Image.alpha_composite(im_rgba, overlay)

    # Convert to base64 for API response instead of saving
    buffered = io.BytesIO()
    composite.save(buffered, format="PNG")
    segmented_image_b64 = base64.b64encode(buffered.getvalue()).decode('utf-8')
    logging.info(f"Generated segmented image (base64)")
    
    
    # Get textual analysis
    logging.info("Requesting textual analysis...")
    analysis_text = "Analysis not available"
    try:
        analysis_resp = client.models.generate_content(
            model=MODEL_NAME,
            contents=[SYSTEM_PROMPT, im],
            config=types.GenerateContentConfig(
                **ANALYSIS_CONFIG,
                thinking_config=types.ThinkingConfig(
                    thinking_budget=-1,
                    include_thoughts=False
                )
            )
        )
        analysis_text = getattr(analysis_resp, "text", "").strip()

        if not analysis_text:
            analysis_text = "No analysis generated"
            logging.warning("Empty analysis text received")

        logging.info(f"Generated analysis ({len(analysis_text)} characters)")
        
    except Exception as e:
        logging.error(f"Analysis failed: {e}")


    # Return results for API
    return {
    "status": "success",
    "segmentation": items,
    "analysis": analysis_text,
    "segmented_image_base64": segmented_image_b64,  # ✅ Base64 works!
    "detections_count": len(items),
    "image_dimensions": {"width": img_w, "height": img_h}
}

if __name__ == "__main__":
    extract_segmentation_and_analysis()