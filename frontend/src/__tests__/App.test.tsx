import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AppRoutes } from "../App";
import { AppProvider } from "../hooks/useAppContext";

vi.mock("react-chartjs-2", () => ({
  Line: () => <div data-testid="mock-line-chart" />,
  Doughnut: () => <div data-testid="mock-doughnut-chart" />,
  Bar: () => <div data-testid="mock-bar-chart" />,
}));

describe("DataVision Energy SPA", () => {
  it("redirige a /login y muestra acceso y tabs de autenticación cuando no hay sesión", async () => {
    localStorage.clear();
    render(
      <AppProvider>
        <MemoryRouter initialEntries={["/dashboard"]}>
          <AppRoutes />
        </MemoryRouter>
      </AppProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Acceso a la plataforma")).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: "Iniciar sesión" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Registrarse" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Recuperar" })).toBeInTheDocument();
  });

  it("permite renderizar la página de login directamente con credenciales demo", () => {
    render(
      <AppProvider>
        <MemoryRouter initialEntries={["/login"]}>
          <AppRoutes />
        </MemoryRouter>
      </AppProvider>
    );

    expect(screen.getByLabelText("Correo electrónico")).toHaveValue(
      "andres.montero@datavision.energy"
    );
    expect(
      screen.getByRole("button", { name: /Autocompletar cuenta demo/i })
    ).toBeInTheDocument();
  });
});
