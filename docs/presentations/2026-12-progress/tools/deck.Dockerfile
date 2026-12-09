# Deck tools image (rccar-deck:local): offscreen 3D renders (pyvista + OSMesa),
# deck build (python-pptx) and visual QA (LibreOffice -> PDF -> PNG).
# Build: make deck-image
FROM python:3.13-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      libosmesa6 libgl1 libglu1-mesa libxrender1 libgomp1 \
      libreoffice-impress fonts-liberation fonts-crosextra-carlito fonts-crosextra-caladea \
      poppler-utils libcairo2 \
 && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
      pyvista==0.49.3 vtk==9.7.2 trimesh==5.2.2 \
      python-pptx==1.0.2 cairosvg==2.9.1 matplotlib==3.11.2 pillow==13.0.0

ENV VTK_DEFAULT_OPENGL_WINDOW=vtkOSOpenGLRenderWindow \
    PYVISTA_OFF_SCREEN=true \
    HOME=/tmp
