from flask import Flask, request, jsonify
from X_Ray_image_analyser import extract_segmentation_and_analysis
from company_details import *
from person_details import *

app = Flask(__name__)
@app.route("/analyze", methods=["POST"])
def analyze_image():
    if 'image' not in request.files:
        return jsonify({"error": "No image provided"}), 400
    
    image_file = request.files['image']
    
    result = extract_segmentation_and_analysis(image_file)
    return jsonify(result)

@app.route("/Company_data", methods=["POST"])
def company_search():
    data = request.get_json()
    if not data or "query" not in data:
        return jsonify({"error": "query is required"}), 400

    result = company_info(data["query"])

    # result is already JSON text
    return result, 200


@app.route("/person_data", methods=["POST"])
def personal_data_search():
    data = request.get_json()
    company_list = data.get("company_list")
    intent = data.get("intent")
        # Case 1: both missing
    if not company_list and not intent:
        return jsonify({
            "error": "At least one of 'company_list' or 'intent' must be provided"
        }), 400
    
    # Default intent if only company list is provided
    if company_list and not intent:
        intent = (
            "return only C-Suite level executives like CEOs, Founders, "
            "VPs, Directors, Heads, Partners, decision makers"
        )

    # Build query dynamically
    if company_list and intent:
        companies = ", ".join(company_list)
        query = f"Find {intent} at the following companies: {companies}."
    elif intent:
        query = f"Find {intent}."


    result = person_info(query)

    # result is already JSON text
    return result, 200

if __name__ == "__main__":
    app.run(port=8000, debug=True)