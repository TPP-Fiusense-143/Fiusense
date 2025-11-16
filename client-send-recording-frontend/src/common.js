export const saveConfig = async (ponderaciones, windowSizeSec, fps) => {
  try {
    // Convertimos ponderaciones (ej: {happy:0.5, sad:0.2, ...})
    const ponderacionesArray = Object.entries(ponderaciones).map(([name, value]) => ({
      name,
      value
    }));

    // Agregamos windowSizeSec y fps como parámetros individuales
    const otherParams = [
      { name: "windowSizeSec", value: windowSizeSec },
      { name: "fps", value: fps },
    ];

    // Payload final a enviar
    const payload = [...ponderacionesArray, ...otherParams];

    await fetch("http://localhost:8004/save-config-params", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    console.log("✅ Configuración guardada correctamente");
  } catch (error) {
    console.error("❌ Error guardando configuración", error);
  }
};
