from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from typing import List
from pydantic import BaseModel
from app.satellite import search_sentinel2_imagery, create_rgb_image

app = FastAPI(title="Satellite Imagery API")

# Configure CORS to allow your frontend to make requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite's default port
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SearchRequest(BaseModel):
    bbox: List[float]  # [min_lon, min_lat, max_lon, max_lat]
    start_date: str
    end_date: str
    max_cloud_cover: int = 20

@app.get("/")
async def root():
    return {"message": "Satellite Imagery API is running"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/api/search")
async def search_imagery(request: SearchRequest):
    """
    Search for Sentinel-2 imagery
    Example request body:
    {
        "bbox": [-122.5, 37.7, -122.3, 37.8],
        "start_date": "2024-01-01",
        "end_date": "2024-01-31",
        "max_cloud_cover": 20
    }
    """
    try:
        results = await search_sentinel2_imagery(
            bbox=request.bbox,
            start_date=request.start_date,
            end_date=request.end_date,
            max_cloud_cover=request.max_cloud_cover
        )
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    

class ImageRequest(BaseModel):
    red_url: str
    green_url: str
    blue_url: str

@app.post("/api/image")
async def get_rgb_image(request: ImageRequest):
    """
    Fetch RGB bands and return composite image
    Example request body:
    {
        "red_url": "https://..../B04.tif",
        "green_url": "https://..../B03.tif",
        "blue_url": "https://..../B02.tif"
    }
    """
    try:
        image_bytes = await create_rgb_image(
            red_url=request.red_url,
            green_url=request.green_url,
            blue_url=request.blue_url
        )
        return Response(content=image_bytes, media_type="image/png")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))