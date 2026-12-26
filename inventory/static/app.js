document.querySelectorAll("form.delete").forEach(form => {
  form.addEventListener("submit", event => {
    if (!confirm("¿Eliminar este registro?")) event.preventDefault();
  });
});

const scan = document.querySelector("#scan");
if (scan && window.BarcodeDetector && navigator.mediaDevices?.getUserMedia) {
  const video = document.querySelector("video");
  const message = document.querySelector("#msg");
  let stream;
  function stop() {
    stream?.getTracks().forEach(track => track.stop());
    stream = null;
    video.srcObject = null;
    video.hidden = true;
    scan.textContent = "Usar cámara";
  }
  window.addEventListener("pagehide", stop);
  scan.hidden = false;
  scan.onclick = async () => {
    if (stream) return stop();
    scan.disabled = true;
    message.textContent = "";
    try {
      const reader = new BarcodeDetector();
      stream = await navigator.mediaDevices.getUserMedia({video: {facingMode: "environment"}});
      video.srcObject = stream;
      video.hidden = false;
      await video.play();
      scan.disabled = false;
      scan.textContent = "Cerrar cámara";
      const current = stream;
      while (stream === current && current) {
        const [result] = await reader.detect(video);
        if (stream !== current) return;
        if (result) {
          document.querySelector("#id_codigo_barras").value = result.rawValue;
          document.querySelector("#id_producto").value = "";
          stop();
          break;
        }
        await new Promise(resolve => setTimeout(resolve, 220));
      }
    } catch {
      stop();
      message.textContent = "Introduce el código manualmente o elige el producto.";
    } finally {
      scan.disabled = false;
    }
  };
}
