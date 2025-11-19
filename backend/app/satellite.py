import httpx
import rasterio
from rasterio.io import MemoryFile
from PIL import Image
import numpy as np
from io import BytesIO
from typing import List, Dict, Any, Tuple

STAC_API_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"

async def search_sentinel2_imagery(
    bbox: List[float],  # [min_lon, min_lat, max_lon, max_lat]
    start_date: str,    # "2024-01-01"
    end_date: str,      # "2024-01-31"
    max_cloud_cover: int = 20
) -> Dict[str, Any]:
    """
    Search for Sentinel-2 imagery using STAC API
    """
    search_params = {
        "collections": ["sentinel-2-l2a"],  # Level 2A (surface reflectance)
        "bbox": bbox,
        "datetime": f"{start_date}T00:00:00Z/{end_date}T23:59:59Z",
        "query": {
            "eo:cloud_cover": {
                "lt": max_cloud_cover
            }
        },
        "limit": 10
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{STAC_API_URL}/search",
            json=search_params,
            timeout=30.0
        )
        response.raise_for_status()
        return response.json()
    

async def fetch_band_data(url: str) -> np.ndarray:
    """
    Fetch a single band from a URL and return as numpy array
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(url, timeout=60.0)
        response.raise_for_status()
        
        # Read GeoTIFF with rasterio
        with MemoryFile(response.content) as memfile:
            with memfile.open() as dataset:
                # Read the band data
                return dataset.read(1)
            
def normalize_band(band: np.ndarray, min_val: int = 0, max_val: int = 3000) -> np.ndarray:
    """
    Normalize band values to 0-255 range for display
    Sentinel-2 values typically range 0-10000, but useful data is often 0-3000
    """
    band = np.clip(band, min_val, max_val)
    band = ((band - min_val) / (max_val - min_val) * 255).astype(np.uint8)
    return band

async def create_rgb_image(
    red_url: str,
    green_url: str, 
    blue_url: str,
    bbox: Tuple[float, float, float, float] = None
) -> bytes:
    """
    Fetch RGB bands and create a composite image
    Returns image as PNG bytes
    """
    # Fetch all three bands in parallel
    import asyncio
    red_data, green_data, blue_data = await asyncio.gather(
        fetch_band_data(red_url),
        fetch_band_data(green_url),
        fetch_band_data(blue_url)
    )
    
    # Normalize to 0-255 range
    red_norm = normalize_band(red_data)
    green_norm = normalize_band(green_data)
    blue_norm = normalize_band(blue_data)
    
    # Stack into RGB image
    rgb = np.dstack((red_norm, green_norm, blue_norm))
    
    # Create PIL image
    img = Image.fromarray(rgb)
    
    # If the image is too large, resize for web display
    max_dimension = 2048
    if img.width > max_dimension or img.height > max_dimension:
        img.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)
    
    # Convert to PNG bytes
    buffer = BytesIO()
    img.save(buffer, format='PNG', optimize=True)
    buffer.seek(0)
    
    return buffer.getvalue()