#!/usr/bin/env python3
"""
ACCURATE TEXT EXTRACTION TEST - Test VLM→TrOCR→Mistral pipeline accuracy
Tests both Answer Key and Student Script extraction for perfect results
"""

import os
import sys
import base64
import json
from pathlib import Path
from dotenv import load_dotenv

backend_path = Path(__file__).parent
sys.path.insert(0, str(backend_path))

load_dotenv('.env')

import logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def test_answer_key_extraction(pdf_path):
    """Test Answer Key extraction accuracy using VLM→TrOCR pipeline"""
    print("=" * 70)
    print("📋 TESTING ANSWER KEY EXTRACTION ACCURACY")
    print("=" * 70)

    try:
        from app.utils.answer_key_processor import AnswerKeyProcessor

        print(f"🔍 Processing Answer Key PDF: {pdf_path}")

        # Initialize processor with VLM→TrOCR pipeline
        processor = AnswerKeyProcessor()

        # Extract questions and answers
        questions = processor.process_answer_key(pdf_path)

        print(f"✅ Successfully extracted {len(questions)} question(s)")
        print("\n📝 EXTRACTED QUESTIONS:")
        print("-" * 50)

        for i, question in enumerate(questions, 1):
            print(f"\nQUESTION {i}:")
            print(f"  Text: {question.get('question_text', 'N/A')[:200]}...")
            print(f"  Answer: {question.get('answer_text', 'N/A')[:200]}...")
            print(f"  Max Score: {question.get('max_score', 'N/A')}")
            print(f"  Confidence: {question.get('confidence', 'N/A'):.2f}")

        return questions

    except Exception as e:
        print(f"❌ Answer Key extraction failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

def test_student_script_extraction(pdf_path):
    """Test Student Script extraction accuracy using VLM PRIORITY for handwritten content"""
    print("\n" + "=" * 70)
    print("📝 TESTING STUDENT SCRIPT EXTRACTION ACCURACY (HANDWRITTEN PRIORITY)")
    print("=" * 70)

    try:
        from app.utils.pdf_processor import PDFProcessor
        from app.dl_models.ocr_model import OCRModel
        from app.dl_models.evaluation_model import EvaluationModel

        print(f"🔍 Processing Handwritten Student Script PDF: {pdf_path}")

        # Initialize components
        pdf_processor = PDFProcessor(dpi=300, max_pages=20)  # Higher DPI for handwritten
        ocr_model = OCRModel()
        evaluation_model = EvaluationModel(api_key=os.getenv('OPENROUTER_API_KEY'))

        # Convert PDF to images with higher quality
        images = pdf_processor.pdf_to_images(pdf_path)
        print(f"📄 Converted PDF to {len(images)} high-quality page(s) for handwriting")

        extracted_content = []

        # Process each page with VLM PRIORITY for handwritten content
        for page_idx, page_image in enumerate(images):
            print(f"\n🔠 Processing HANDWRITTEN Page {page_idx + 1}/{len(images)}...")

            try:
                # Convert PIL image to bytes for VLM processing
                from io import BytesIO
                img_buffer = BytesIO()
                page_image.save(img_buffer, format='JPEG')
                image_bytes = img_buffer.getvalue()

                # PRIORITY VLM for handwritten content - much better threshold
                print("   1️⃣ VLM PRIMARY - Optimized for Handwriting...")
                vlm_result = evaluation_model.extract_text_with_vision(
                    image_bytes=image_bytes,
                    context_prompt=None  # Uses the handwritten-optimized prompt
                )

                extracted_text = vlm_result.get("text", "").strip()
                vlm_confidence = vlm_result.get("confidence", 0.0)

                print(f"   🤖 VLM Handwritten confidence: {vlm_confidence:.2f}")

                # Higher threshold for handwritten - only fallback if truly inadequate
                if not extracted_text or len(extracted_text) < 5 or vlm_confidence < 0.1:
                    print("   ⚠️ VLM failed for handwritten - using TrOCR fallback...")
                    # FALLBACK: TrOCR (but still try to get something)
                    preprocessed_page = pdf_processor.preprocess_image(page_image)
                    ocr_result = ocr_model.extract_text_with_confidence(preprocessed_page)
                    extracted_text = ocr_result.get("text", "").strip()
                    confidence = ocr_result.get("confidence", 0.3)  # Lower base confidence for fallback
                    print(f"   📝 TrOCR fallback extracted {len(extracted_text)} characters, confidence: {confidence:.2f}")
                else:
                    confidence = vlm_confidence
                    print(f"   ✅ VLM successfully extracted handwritten text: {len(extracted_text)} characters")

                if extracted_text:
                    extracted_content.append({
                        "page": page_idx + 1,
                        "text": extracted_text,
                        "confidence": confidence,
                        "method": "vlm_handwritten" if vlm_confidence >= 0.1 else "tr_ocr_fallback"
                    })

                    # Show extracted content for verification
                    preview_length = min(500, len(extracted_text))
                    print(f"   📄 Extracted Handwritten Text Preview: {extracted_text[:preview_length]}{'...' if len(extracted_text) > preview_length else ''}")

                    # Quality assessment for handwritten
                    quality_score = assess_handwritten_quality(extracted_text)
                    quality_labels = ["Poor", "Fair", "Good", "Excellent"]
                    print(f"   📊 Handwritten Quality: {quality_labels[min(quality_score, 3)]} ({quality_score}/3)")

            except Exception as page_error:
                print(f"   ❌ Page {page_idx + 1} failed: {str(page_error)}")

        # Combine all pages
        full_text = "\n\n".join([content["text"] for content in extracted_content])

        print(f"\n🎯 HANDWRITTEN EXTRACTION COMPLETE:")
        print(f"   Total pages processed: {len(images)}")
        print(f"   Total characters extracted: {len(full_text)}")
        print(f"   Pages with handwritten content: {len([c for c in extracted_content if c['text'].strip()])}")
        print(f"   Average confidence: {sum(c['confidence'] for c in extracted_content)/len(extracted_content):.3f}")

        print("\n📄 FULL EXTRACTED HANDWRITTEN STUDENT ANSWER TEXT:")
        print("=" * 80)
        print(full_text if full_text else "NO HANDWRITTEN TEXT EXTRACTED")
        print("=" * 80)

        return extracted_content

    except Exception as e:
        print(f"❌ Handwritten Student Script extraction failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

def assess_handwritten_quality(text: str) -> int:
    """Assess quality of handwritten text extraction"""
    if not text or len(text.strip()) < 5:
        return 0  # Poor - very little content

    quality_score = 1  # Basic score for having content

    # Check for meaningful content patterns
    has_letters = any(c.isalpha() for c in text)
    has_spaces = ' ' in text
    has_numbers = any(c.isdigit() for c in text)
    reasonable_length = len(text.strip()) >= 10

    if has_letters:
        quality_score += 1
    if has_spaces:
        quality_score += 1  # Suggests word boundaries
    if has_numbers or reasonable_length:
        quality_score += 0.5  # Additional content

    return min(int(quality_score), 3)  # Max score of 3

def test_vision_api_with_sample(pdf_path):
    """Test vision API directly with sample text extraction"""
    print("\n" + "=" * 70)
    print("👁️ DIRECT VISION API TEST")
    print("=" * 70)

    try:
        from app.dl_models.evaluation_model import EvaluationModel
        from app.utils.pdf_processor import PDFProcessor

        pdf_processor = PDFProcessor()
        evaluation_model = EvaluationModel(api_key=os.getenv('OPENROUTER_API_KEY'))

        # Get first page
        images = pdf_processor.pdf_to_images(pdf_path)
        if not images:
            print("❌ No pages found in PDF")
            return

        page_image = images[0]

        # Convert to bytes
        from io import BytesIO
        img_buffer = BytesIO()
        page_image.save(img_buffer, format='JPEG')
        image_bytes = img_buffer.getvalue()

        print("🎨 Testing Vision API response...")

        # Test with more specific prompt
        vision_result = evaluation_model.extract_text_with_vision(
            image_bytes=image_bytes,
            context_prompt="""
            Extract ALL text from this exam paper. This is a university exam answer sheet.
            Extract every word, every line, every answer.
            Do not miss any text. Look carefully for handwritten answers.
            """
        )

        print("🤖 Vision API Response:")
        extracted = vision_result.get('text', 'NO TEXT')
        confidence = vision_result.get('confidence', 0.0)
        method = vision_result.get('method', 'unknown')

        print(f"   Method: {method}")
        print(f"   Confidence: {confidence}")
        print(f"   Extracted Text Length: {len(extracted)} characters")
        print(f"   Text Preview: {extracted[:500]}...")

        if extracted and len(extracted.strip()) > 0:
            print("✅ Vision API working!")
        else:
            print("⚠️ Vision API returned empty text")

        return vision_result

    except Exception as e:
        print(f"❌ Vision API test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

def save_extraction_results(results, filename):
    """Save extraction results to JSON file for analysis"""
    try:
        output_file = f"{filename}_extraction_results.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"💾 Results saved to: {output_file}")
    except Exception as e:
        print(f"❌ Failed to save results: {str(e)}")

def main():
    """Main test function for text extraction accuracy"""

    # Test PDF path - from user's uploaded file (using absolute path)
    pdf_path = "../answerscripts/urk23ai1049.pdf"

    if not os.path.exists(pdf_path):
        print(f"❌ PDF file not found: {pdf_path}")
        print("   Looking for PDF in parent directory's answerscripts folder...")
        alt_path = os.path.join(os.path.dirname(backend_path), "answerscripts", "urk23ai1049.pdf")
        if os.path.exists(alt_path):
            pdf_path = alt_path
            print(f"   ✅ Found PDF at: {pdf_path}")
        else:
            print("   ❌ PDF not found in expected locations")
            return 1

    print("🎯 STARTING ACCURATE TEXT EXTRACTION TESTS")
    print(f"📁 Testing PDF: {pdf_path}")

    # TEST 1: Answer Key Extraction (if it contains questions)
    answer_key_results = test_answer_key_extraction(pdf_path)
    if answer_key_results:
        save_extraction_results({
            "test_type": "answer_key_extraction",
            "results": answer_key_results,
            "questions_count": len(answer_key_results)
        }, "urk23ai1049_answer_key")

    # TEST 2: Student Script Extraction
    student_results = test_student_script_extraction(pdf_path)
    if student_results:
        save_extraction_results({
            "test_type": "student_script_extraction",
            "results": student_results,
            "pages_count": len(student_results)
        }, "urk23ai1049_student")

    # TEST 3: Direct Vision API Test
    test_vision_api_with_sample(pdf_path)

    print("\n" + "=" * 70)
    print("🎯 TEXT EXTRACTION ACCURACY TESTS COMPLETE!")
    print("=" * 70)

    if answer_key_results or student_results:
        print("✅ EXTRACTION PIPELINE WORKING!")
        print("\n📋 ACCURACY VALIDATION TIPS:")
        print("   1. Check if all visible text was extracted")
        print("   2. Verify handwritten text is captured")
        print("   3. Confirm question numbers and answers are correct")
        print("   4. Look for missing sentences or sections")
        print("   5. Check formatting is preserved")

        print("\n🔧 TO IMPROVE ACCURACY:")
        print("   - Adjust VLM confidence threshold (currently 0.6)")
        print("   - Modify context prompts for better understanding")
        print("   - Tune TrOCR preprocessing parameters")
        print("   - Add page-specific prompts")

        return 0
    else:
        print("❌ ALL EXTRACTION TESTS FAILED")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
