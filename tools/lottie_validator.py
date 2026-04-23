import json
import os

def validate_and_save_lottie(json_data, output_file):
    required_keys = ["v", "fr", "ip", "op", "w", "h", "layers"]
    for key in required_keys:
        if key not in json_data:
            raise ValueError(f"Missing required key in Lottie JSON: {key}")

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(json_data, f, ensure_ascii=False, indent=4)

    print(f"Lottie JSON file saved successfully to {output_file}")
    return True

if __name__ == "__main__":
    sample_lottie_data = {
        "v": "5.7.4",
        "fr": 30,
        "ip": 0,
        "op": 60,
        "w": 500,
        "h": 500,
        "layers": []
    }

    output_path = "mascot_animation.json"
    validate_and_save_lottie(sample_lottie_data, output_path)