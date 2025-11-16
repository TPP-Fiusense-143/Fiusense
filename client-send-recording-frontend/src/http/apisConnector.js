const GATEWAY_IMAGE_API_URL = "http://localhost:8001/";
const GATEWAY_HEARTRATE_API_URL = "http://localhost:8000/";
const VIDEO_STORAGE_API_URL = "http://localhost:8003/";
const EMOTION_RESULT_API_URL = "http://localhost:8004/";

export async function fetchGatewayImageApi(endpoint, method, data, isJson = true) {
    return await fetchApi(GATEWAY_IMAGE_API_URL + endpoint, method, data, isJson);
}

export async function fetchGatewayHeartRateApi(endpoint, method, data, isJson = true) {
    return await fetchApi(GATEWAY_HEARTRATE_API_URL + endpoint, method, data, isJson);
}

export async function fetchVideoStorageApi(endpoint, method, data, isJson = true) {
    return await fetchApi(VIDEO_STORAGE_API_URL + endpoint, method, data, isJson);
}

export async function fetchEmotionResultApi(endpoint, method, data, isJson = true) {
    return await fetchApi(EMOTION_RESULT_API_URL + endpoint, method, data, isJson);
}

async function fetchApi(apiUrl, method, data, isJson) {
    try {
        const headers = {}
        if (isJson)
            headers["Content-Type"] = 'application/json';

        const response = await fetch(apiUrl, {
            method: method,
            headers: headers,
            body: (isJson ? JSON.stringify(data) : data)
        });

        if (response.ok) {
            console.log("✅ Endpoint: " + method + "/" + apiUrl + " ejecutado correctamente");
        } else {
            console.error("❌ Un error ocurrio al ejecutar el endpoint: " + method + "/" + apiUrl + " detalle: " + response.statusText);
        }

        return response
    } catch (error) {
        console.error("❌ Un error inesperado ocurrio al ejecutar el endpoint: " + method + "/" + apiUrl + " ex: " + error);
    }
}