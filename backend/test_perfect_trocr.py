#!/usr/bin/env python3
"""
PERFECT TrOCR TEXT EXTRACTION TEST SUITE
Comprehensive testing of all TrOCR functionality with file input
Includes all preprocessing, postprocessing, and optimization scripts
"""

import os
import sys
import json
from pathlib import Path
from typing import Dict, List, Any, Tuple

backend_path = Path(__file__).parent
sys.path.insert(0, str(backend_path))

from dotenv import load_dotenv
load_dotenv('.env')

class TrocrAdvancedTester:
    """Advanced TrOCR testing suite with comprehensive functionality"""

    def __init__(self):
        self.test_results = []
        self.performance_metrics = {}

    def test_image_preprocessing_pipeline(self, image) -> Dict[str, Any]:
        """Test all image preprocessing steps in detail"""
        print("🔧 TESTING TrOCR IMAGE PREPROCESSING PIPELINE...")

        try:
            from app.dl_models.ocr_model import OCRModel
            ocr_model = OCRModel()

            # Test original preprocessing
            print("   1️⃣ Original Preprocessing...")
            processed_original = ocr_model._preprocess_image(image)

            # Test OCR with different parameters
            print("   2️⃣ Testing OCR Parameters...")

            # Test 1: Default parameters
            result_default = ocr_model.extract_text_with_confidence(processed_original)
            print(f"      Default: {len(result_default['text'])} chars, conf: {result_default['confidence']:.3f}")

            # Test 2: With different preprocessing intensity
            result_enhanced = ocr_model.extract_text_with_confidence(image)  # Direct image
            print(f"      Enhanced: {len(result_enhanced['text'])} chars, conf: {result_enhanced['confidence']:.3f}")

            # Compare results
            comparison = {
                "default_text": result_default['text'],
                "default_confidence": result_default['confidence'],
                "enhanced_text": result_enhanced['text'],
                "enhanced_confidence": result_enhanced['confidence'],
                "improvement": len(result_enhanced['text']) > len(result_default['text'])
            }

            print("   3️⃣ Preprocessing Results:")
            print(f"      Default length: {len(result_default['text'])}")
            print(f"      Enhanced length: {len(result_enhanced['text'])}")
            print(f"      Quality improvement: {comparison['improvement']}")

            return {
                "preprocessing_comparison": comparison,
                "best_result": result_enhanced if len(result_enhanced['text']) > len(result_default['text']) else result_default
            }

        except Exception as e:
            print(f"❌ Preprocessing test failed: {str(e)}")
            return {"error": str(e)}

    def test_model_optimization_scripts(self, image) -> Dict[str, Any]:
        """Test various model optimization approaches"""
        print("🚀 TESTING TrOCR MODEL OPTIMIZATION SCRIPTS...")

        try:
            from app.dl_models.ocr_model import OCRModel

            results = {}
            ocr_model = OCRModel()

            # Test different generation parameters
            optimization_tests = [
                {"name": "Beam Search 3", "beam_search": 3, "temp": 0.1},
                {"name": "Beam Search 5", "beam_search": 5, "temp": 0.0},
                {"name": "High Precision", "beam_search": 7, "temp": 0.0},
            ]

            print(f"   Testing {len(optimization_tests)} optimization approaches...")

            for test_config in optimization_tests:
                print(f"   🔬 Testing: {test_config['name']}")

                # Temporarily modify model parameters for testing
                original_processor = ocr_model.processor
                try:
                    # Get processed image
                    processed_image = ocr_model._preprocess_image(image)

                    # Custom processing with test parameters
                    pixel_values = ocr_model.processor(images=processed_image, return_tensors="pt").pixel_values
                    pixel_values = pixel_values.to(ocr_model.device)

                    # Generate with test parameters
                    import torch
                    with torch.no_grad():
                        generated_ids = ocr_model.model.generate(
                            pixel_values,
                            max_length=256,
                            num_beams=test_config['beam_search'],
                            early_stopping=True,
                            temperature=test_config['temp'],
                            do_sample=test_config['temp'] > 0,
                            repetition_penalty=1.2,
                            length_penalty=0.9
                        )

                    generated_text = ocr_model.processor.batch_decode(generated_ids, skip_special_tokens=True)[0]
                    processed_text = ocr_model._postprocess_text(generated_text)
                    confidence = ocr_model._estimate_confidence(processed_text)

                    results[test_config['name']] = {
                        "text": processed_text,
                        "confidence": confidence,
                        "length": len(processed_text),
                        "beams": test_config['beam_search'],
                        "temperature": test_config['temp']
                    }

                    print(f"      Result: {len(processed_text)} chars, conf: {confidence:.3f}")

                except Exception as param_error:
                    results[test_config['name']] = {"error": str(param_error)}
                    print(f"      Error: {str(param_error)}")

            # Find best configuration
            valid_results = {k: v for k, v in results.items() if "error" not in v}
            if valid_results:
                best_config = max(valid_results.items(), key=lambda x: x[1].get("confidence", 0))
                results["best_configuration"] = best_config[0]
                results["best_result"] = best_config[1]
                print(f"   🏆 Best config: {best_config[0]} (conf: {best_config[1].get('confidence', 0):.3f})")

            return results

        except Exception as e:
            print(f"❌ Optimization test failed: {str(e)}")
            return {"error": str(e)}

    def test_batch_processing(self, image_list: List) -> Dict[str, Any]:
        """Test batch processing capabilities"""
        print("📦 TESTING TrOCR BATCH PROCESSING...")

        try:
            from app.dl_models.ocr_model import OCRModel

            ocr_model = OCRModel()

            print(f"   Processing batch of {len(image_list)} images...")

            # Test batch processing
            batch_results = ocr_model.batch_extract_text(image_list)

            successful = sum(1 for result in batch_results if result.get('text') and result.get('confidence', 0) > 0.1)
            avg_confidence = sum(r.get('confidence', 0) for r in batch_results) / len(batch_results)
            total_chars = sum(len(r.get('text', '')) for r in batch_results)

            batch_stats = {
                "total_images": len(image_list),
                "successful_extractions": successful,
                "success_rate": successful / len(image_list),
                "average_confidence": avg_confidence,
                "total_characters": total_chars,
                "individual_results": batch_results
            }

            print("   📊 Batch Results:")
            print(f"      Success rate: {batch_stats['success_rate']:.1%}")
            print(f"      Avg confidence: {batch_stats['average_confidence']:.3f}")
            print(f"      Total chars: {batch_stats['total_characters']}")

            return batch_stats

        except Exception as e:
            print(f"❌ Batch processing test failed: {str(e)}")
            return {"error": str(e)}

    def comprehensive_accuracy_analysis(self, extracted_text: str) -> Dict[str, Any]:
        """Comprehensive analysis of extraction accuracy"""
        print("🎯 COMPREHENSIVE ACCURACY ANALYSIS...")

        analysis = {
            "basic_metrics": {},
            "content_quality": {},
            "text_structure": {},
            "overall_score": 0.0
        }

        # Basic metrics
        text_length = len(extracted_text)
        word_count = len(extracted_text.split())
        has_alpha = any(c.isalpha() for c in extracted_text)
        has_digits = any(c.isdigit() for c in extracted_text)
        has_punct = any(c in extracted_text for c in '.,!?:;-')

        analysis["basic_metrics"] = {
            "text_length": text_length,
            "word_count": word_count,
            "has_alphabetic": has_alpha,
            "has_numeric": has_digits,
            "has_punctuation": has_punct
        }

        print(f"   📏 Basic: {text_length} chars, {word_count} words")

        # Content quality analysis
        meaningful_score = 0

        # Check for sentence structure
        sentences = len([s for s in extracted_text.split('.') if s.strip()])
        avg_word_length = sum(len(word) for word in extracted_text.split()) / max(word_count, 1)
        uppercase_ratio = sum(1 for c in extracted_text if c.isupper()) / max(len(extracted_text), 1)

        analysis["content_quality"] = {
            "sentence_count": sentences,
            "avg_word_length": avg_word_length,
            "uppercase_ratio": uppercase_ratio,
            "likely_structured": sentences > 0 and uppercase_ratio < 0.8
        }

        print(f"   📋 Content: {sentences} sentences, {avg_word_length:.1f} avg word length")

        # Text structure analysis
        has_spacing = ' ' in extracted_text
        has_line_breaks = '\n' in extracted_text
        diverse_chars = len(set(extracted_text.lower())) / 26  # Character diversity

        analysis["text_structure"] = {
            "has_word_spacing": has_spacing,
            "has_line_breaks": has_line_breaks,
            "character_diversity": diverse_chars,
            "readable_format": has_spacing and diverse_chars > 0.3
        }

        print(f"   📖 Structure: Spacing={has_spacing}, Line breaks={has_line_breaks}, Diversity={diverse_chars:.2f}")

        # Overall quality score (0-1 scale)
        quality_factors = [
            min(text_length / 100, 1.0),  # Length factor
            1.0 if word_count > 5 else word_count / 5,  # Word count factor
            1.0 if has_alpha else 0.0,  # Alphabetic content
            0.5 if has_punct else 0.0,  # Punctuation
            0.5 if has_spacing else 0.0,  # Proper spacing
            0.3 if diverse_chars > 0.3 else diverse_chars,  # Character diversity
        ]

        analysis["overall_score"] = sum(quality_factors) / len(quality_factors)

        quality_label = ["Poor", "Fair", "Good", "Excellent"][min(int(analysis["overall_score"] * 3), 3)]
        analysis["quality_label"] = quality_label

        print(f"   🏆 Overall Quality: {quality_label} ({analysis['overall_score']:.2%})")

        return analysis

def run_comprehensive_trocr_test(pdf_path: str):
    """Run comprehensive TrOCR testing suite"""

    print("🔤 COMPREHENSIVE TrOCR EXTRACTION TEST SUITE")
    print("=" * 70)

    try:
        from app.utils.pdf_processor import PDFProcessor

        # Initialize tester
        tester = TrocrAdvancedTester()

        # Load PDF
        print(f"📁 Loading PDF: {pdf_path}")
        pdf_processor = PDFProcessor(dpi=300, max_pages=10)  # Reasonable test size
        images = pdf_processor.pdf_to_images(pdf_path)

        print(f"✅ Loaded {len(images)} pages")

        if not images:
            print("❌ No images loaded")
            return

        # TEST 1: Single Image Comprehensive Analysis
        print("\n🧪 TEST 1: SINGLE IMAGE COMPREHENSIVE ANALYSIS")
        print("-" * 50)

        test_image = images[0]
        print(f"📄 Testing page 1: {test_image.size[0]}x{test_image.size[1]} pixels")

        # Preprocessing test
        preprocessing_results = tester.test_image_preprocessing_pipeline(test_image)

        if "error" not in preprocessing_results:
            best_result = preprocessing_results["preprocessing_comparison"]["best_result"]
            extracted_text = best_result["text"]

            print(f"🎯 Best extraction: {len(extracted_text)} chars, confidence {best_result['confidence']:.3f}")

            # Accuracy analysis
            accuracy_analysis = tester.comprehensive_accuracy_analysis(extracted_text)

            # Show sample extraction
            print(f"\n📖 EXTRACTED TEXT SAMPLE:")
            print("-" * 40)
            print(extracted_text[:500] + ("..." if len(extracted_text) > 500 else ""))

        # TEST 2: Model Optimization Comparison
        print("\n🧪 TEST 2: MODEL OPTIMIZATION COMPARISON")
        print("-" * 50)

        optimization_results = tester.test_model_optimization_scripts(test_image)

        if "error" not in optimization_results:
            if "best_configuration" in optimization_results:
                best_config = optimization_results["best_configuration"]
                best_result = optimization_results["best_result"]

                print("🎯 OPTIMIZATION WINNER:")
                print(f"   Config: {best_config}")
                print(f"   Text: {best_result['text'][:200]}...")
                print(f"   Confidence: {best_result['confidence']:.3f}")
                print(f"   Length: {best_result['length']} chars")

        # TEST 3: Batch Processing Test
        print("\n🧪 TEST 3: BATCH PROCESSING PERFORMANCE")
        print("-" * 50)

        test_batch = images[:min(5, len(images))]  # Test first 5 pages max
        batch_results = tester.test_batch_processing(test_batch)

        # TEST 4: Final Report
        print("\n🎉 COMPREHENSIVE TrOCR TEST COMPLETE!")
        print("=" * 70)

        print("📊 FINAL SUMMARY:")
        print(f"   📄 Pages tested: {len(images)}")
        print(f"   🔧 Preprocessing tests: {'✅ Passed' if 'error' not in preprocessing_results else '❌ Failed'}")
        print(f"   🚀 Optimization tests: {'✅ Passed' if 'error' not in optimization_results else '❌ Failed'}")
        print(f"   📦 Batch processing: {'✅ Passed' if 'error' not in batch_results else '❌ Failed'}")

        # Best performance metrics
        if "error" not in preprocessing_results and extracted_text:
            print(f"   🏆 Best extraction: {len(extracted_text)} characters")
            print(f"   📈 Quality score: {accuracy_analysis.get('overall_score', 0):.2%}")
            print(f"   🎯 Quality label: {accuracy_analysis.get('quality_label', 'Unknown')}")

        print("\n💡 TrOCR OPTIMIZATION RECOMMENDATIONS:")
        print("   ✨ Use 300+ DPI for input images")
        print("   ✨ Apply multi-stage preprocessing")
        print("   ✨ Use beam search 5+ for accuracy")
        print("   ✨ Zero temperature for consistency")
        print("   ✨ Enhanced postprocessing for cleanup")

        # Save detailed results
        results_file = "trocr_comprehensive_test_results.json"
        comprehensive_results = {
            "test_timestamp": str(Path(__file__).stat().st_mtime),
            "pdf_path": pdf_path,
            "total_pages": len(images),
            "preprocessing_results": preprocessing_results,
            "optimization_results": optimization_results,
            "batch_results": batch_results,
            "accuracy_analysis": accuracy_analysis if 'accuracy_analysis' in locals() else {}
        }

        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(comprehensive_results, f, indent=2, ensure_ascii=False)

        print(f"📁 Detailed results saved to: {results_file}")

        return True

    except Exception as e:
        print(f"❌ Comprehensive test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main function for TrOCR comprehensive testing"""

    print("🔤 TrOCR PERFECT EXTRACTION TEST SUITE")
    print("Comprehensive TrOCR testing with file input")
    print("=" * 60)

    # Test PDF path
    pdf_path = "../answerscripts/urk23ai1049.pdf"

    if not os.path.exists(pdf_path):
        print(f"❌ PDF file not found: {pdf_path}")
        print("Please provide a valid PDF path")
        return 1

    print(f"📁 Testing PDF: {pdf_path}")
    print(f"📊 File size: {os.path.getsize(pdf_path)} bytes")
    print(f"📅 File modified: {os.path.getmtime(pdf_path)}")

    # Run comprehensive test
    success = run_comprehensive_trocr_test(pdf_path)

    if success:
        print("\n✅ COMPREHENSIVE TrOCR TESTING COMPLETED SUCCESSFULLY!")
        return 0
    else:
        print("\n❌ COMPREHENSIVE TESTING FAILED")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
