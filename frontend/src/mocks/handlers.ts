import { HttpResponse, http } from "msw";

const API_URL = "http://localhost:8000";

export const handlers = [
  http.post(`${API_URL}/api/auth/login/`, () => HttpResponse.json({ access: "test-access-token" })),
  http.get(`${API_URL}/api/auth/me/`, () =>
    HttpResponse.json({
      id: "11111111-1111-1111-1111-111111111111",
      email: "jane@example.com",
      first_name: "Jane",
      last_name: "Doe",
      is_email_verified: true,
    }),
  ),
  http.post(`${API_URL}/api/auth/refresh/`, () =>
    HttpResponse.json({ access: "refreshed-access-token" }),
  ),
  http.post(`${API_URL}/api/auth/logout/`, () => new HttpResponse(null, { status: 204 })),
];
