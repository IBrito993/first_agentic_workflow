# Example Building Specifications

This directory contains example JSON files demonstrating the building specification format for the Real Estate Video Generator POC.

## Example Files

### sample_building_1.json
**Sunset Luxury Apartments** - A high-end residential building
- Type: Residential apartment complex
- Style: Modern luxury
- Location: Miami Beach, FL
- Features: Oceanfront property with premium amenities
- Video style: Cinematic luxury

### sample_building_2.json
**Tech Hub Office Tower** - A commercial office building
- Type: Commercial office tower
- Style: Contemporary glass architecture
- Location: San Francisco, CA
- Features: Modern tech-focused workspace
- Video style: Architectural

## JSON Schema Reference

### Required Fields

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| `project_name` | string | Name of the building project | "Sunset Luxury Apartments" |
| `building_type` | enum | Type of building | "residential", "commercial", or "mixed_use" |
| `address` | string | Full street address | "123 Ocean Boulevard, Miami Beach, FL 33139" |
| `city` | string | City name | "Miami Beach" |
| `num_floors` | integer | Number of floors (1-100) | 12 |

### Optional Fields

| Field | Type | Default | Description | Example |
|-------|------|---------|-------------|---------|
| `state` | string | null | State or province | "FL" |
| `total_area_sqm` | number | null | Total building area in square meters | 8500 |
| `architectural_style` | string | "modern" | Architectural style | "modern luxury", "contemporary", "classical" |
| `facade_materials` | array | ["glass", "concrete"] | Primary building materials | ["glass", "white concrete", "steel"] |
| `color_scheme` | array | ["white", "gray"] | Primary colors | ["white", "blue accent", "gold trim"] |
| `special_features` | array | [] | Notable features | ["rooftop pool", "gym", "parking"] |
| `video_duration_seconds` | integer | 8 | Video duration. Runway supports 4, 6, or 8 seconds. Other values will be mapped to nearest. | 8 |
| `video_style` | string | "cinematic" | Video style | "cinematic", "architectural", "promotional", "luxury" |

## Field Details

### building_type
Choose the most appropriate type:
- **residential**: Apartments, condos, houses, residential complexes
- **commercial**: Office buildings, retail spaces, warehouses
- **mixed_use**: Buildings with both residential and commercial space

### architectural_style
Common styles include:
- modern, contemporary, classical, industrial
- modern luxury, contemporary glass, classical revival
- minimalist, art deco, brutalist, postmodern

### facade_materials
Common materials:
- glass, steel, concrete, brick, wood
- reflective glass, aluminum, stone, marble
- composite panels, terracotta, metal cladding

### color_scheme
Describe the primary colors visible in the building:
- ["white", "gray"] - Monochrome modern
- ["glass blue", "silver", "black"] - Contemporary glass
- ["red brick", "cream", "dark brown"] - Traditional
- ["white", "blue accent", "gold trim"] - Luxury coastal

### special_features
Highlight unique or premium features:
- Amenities: pool, gym, spa, theater room, coworking space
- Sustainable: solar panels, green roof, rainwater harvesting
- Technology: smart home, EV charging, fiber internet
- Location: waterfront, mountain view, downtown, park adjacent
- Design: rooftop terrace, floor-to-ceiling windows, double-height lobby

### video_style
Choose the style that matches your marketing goals:
- **cinematic**: Dramatic, movie-like quality with dynamic camera movements
- **architectural**: Professional, steady shots emphasizing design details
- **promotional**: Energetic, marketing-focused with multiple angles
- **luxury**: Elegant, slow camera movements emphasizing premium quality
- **cinematic luxury**: Combines dramatic cinematography with luxury emphasis

## Creating Your Own Specifications

1. Copy one of the example files
2. Update the required fields with your building information
3. Customize optional fields as needed
4. Validate your JSON:
   ```bash
   python -m json.tool your_building.json
   ```
5. Test with the CLI:
   ```bash
   python run_poc.py your_building.json
   ```

## Tips for Better Video Results

### 1. Be Specific with Architectural Style
Instead of just "modern", use descriptive terms:
- ❌ "modern"
- ✅ "modern luxury with clean lines and floor-to-ceiling windows"

### 2. Choose Materials Wisely
Materials heavily influence the AI's visual output:
- Glass + Steel = Contemporary/Modern
- Brick + Wood = Traditional/Warm
- Concrete + Glass = Industrial/Minimalist

### 3. Limit Special Features
List only the most impressive 3-5 features:
- ❌ 20 features listed
- ✅ Top 5 most marketable features

### 4. Match Video Style to Building
- Luxury residential → "cinematic luxury"
- Modern office → "architectural"
- Mixed-use development → "promotional"

### 5. Duration Guidelines
**Important:** Runway only supports 4, 6, or 8 second videos.

- 4 seconds: Quick establishing shot of the building
- 6 seconds: Single view with smooth camera movement
- 8 seconds: Exterior view with feature highlight or transition

## Validation

Test your JSON file for errors:

```bash
# Via API
curl -X POST "http://localhost:8000/api/validate" \
  -H "Content-Type: application/json" \
  -d @your_building.json

# Via Python
python -c "
from src.input_processor import process_json_file
spec = process_json_file('your_building.json')
print(f'✅ Valid: {spec.project_name}')
"
```

## Cost Estimates

| Duration (requested) | Actual Duration | Prompt Cost | Video Cost | Total |
|---------------------|-----------------|-------------|------------|-------|
| 4-5 sec             | 4 sec           | $0.02       | $0.20      | $0.22 |
| 6-7 sec             | 6 sec           | $0.02       | $0.30      | $0.32 |
| 8+ sec              | 8 sec           | $0.02       | $0.40      | $0.42 |

*Based on Runway Gen-3 veo3.1 pricing (~$0.05/second) + GPT-4 prompt generation*

**Note:** Runway only supports 4, 6, or 8 second durations. Requested durations are automatically mapped to the nearest supported value.

## Troubleshooting

### "Validation Failed" Error
- Check that all required fields are present
- Ensure `num_floors` is between 1 and 100
- Verify `video_duration_seconds` is between 5 and 30
- Confirm `building_type` is one of: residential, commercial, mixed_use

### "Video Quality Not as Expected"
- Be more specific with architectural_style
- Add more descriptive facade_materials
- Choose a video_style that matches your building type
- Adjust special_features to highlight key selling points

### JSON Syntax Error
- Validate JSON syntax: https://jsonlint.com/
- Check for trailing commas
- Ensure all strings use double quotes
- Verify array syntax with square brackets

## Need Help?

- Check the main README.md for setup instructions
- Review API documentation: http://localhost:8000/docs
- Open an issue on GitHub
