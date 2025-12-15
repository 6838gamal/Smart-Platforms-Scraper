from fastapi import FastAPI, Form, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
import httpx
from bs4 import BeautifulSoup
import io
import csv

app = FastAPI()

cache = []

HTML = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>Web Data Extractor</title>
<style>
body { font-family: Arial; padding: 40px; max-width: 700px; margin:auto; }
input { width: 100%; padding: 10px; }
button { padding: 10px 15px; margin-top: 10px; }
#loader { display:none; margin-top:20px; }
#downloads { display:none; margin-top:20px; }
.progress { background:#eee; height:10px; border-radius:5px; overflow:hidden; }
.bar {
  height:100%;
  width:100%;
  background:#4caf50;
  animation: move 1.2s infinite;
}
@keyframes move {
  from { transform: translateX(-100%); }
  to { transform: translateX(100%); }
}
</style>
</head>

<body>
<h2>Web Page Data Extractor</h2>

<input id="url" placeholder="Enter page URL" />
<button onclick="extract()">Start Extraction</button>

<div id="loader">
  <p>Extracting data...</p>
  <div class="progress"><div class="bar"></div></div>
</div>

<div id="downloads">
  <p>Done ✅</p>
  <a href="/download/txt"><button>Download TXT</button></a>
  <a href="/download/csv"><button>Download CSV</button></a>
</div>

<script>
function extract() {
  const url = document.getElementById("url").value;
  if (!url) return alert("Enter URL");

  document.getElementById("downloads").style.display="none";
  document.getElementById("loader").style.display="block";

  const formData = new FormData();
  formData.append("url", url);

  fetch("/extract", {
    method:"POST",
    body: formData   // multipart/form-data
  })
  .then(r => r.json())
  .then(data => {
    document.getElementById("loader").style.display="none";
    if (data.status === "ok") {
      document.getElementById("downloads").style.display="block";
    } else {
      alert("Error: " + data.message);
    }
  })
  .catch(() => {
    document.getElementById("loader").style.display="none";
    alert("Request failed");
  });
}
</script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
async def home():
    return HTML


# multipart/form-data endpoint
@app.post("/extract")
async def extract(
    url: str = Form(...),
    extra_file: UploadFile | None = File(None)  # جاهز للتوسع
):
    try:
        async with httpx.AsyncClient(
            timeout=10,
            headers={"User-Agent": "Mozilla/5.0"}
        ) as client:
            response = await client.get(url)

        soup = BeautifulSoup(response.text, "html.parser")

        data = [
            p.get_text(strip=True)
            for p in soup.find_all("p")
            if p.get_text(strip=True)
        ]

        cache.clear()
        cache.extend(data)

        return JSONResponse({
            "status": "ok",
            "count": len(data)
        })

    except Exception as e:
        return JSONResponse({
            "status": "error",
            "message": str(e)
        }, status_code=400)


@app.get("/download/txt")
async def download_txt():
    content = "\n".join(cache)
    return StreamingResponse(
        io.BytesIO(content.encode()),
        media_type="text/plain",
        headers={"Content-Disposition": "attachment; filename=data.txt"}
    )


@app.get("/download/csv")
async def download_csv():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Text"])
    for row in cache:
        writer.writerow([row])

    return StreamingResponse(
        io.BytesIO(output.getvalue().encode()),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=data.csv"}
    )
