import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import ConfirmacionGasto from '../features/gastos/ConfirmacionGasto'
import { mensajeDeError } from '../api/errores'

const propuesta = {
  rubroCodigo: 'TRA',
  rubroNombre: 'Transporte',
  saldoResultante: '5500000.00',
  campos: [
    {
      campo: 'proveedor',
      valor: 'Proveedor Demo S.A.S.',
      confianza: 0.97,
      requiereRevision: false,
    },
    {
      campo: 'nit',
      valor: '9001234566',
      confianza: 0.71,
      requiereRevision: true,
    },
  ],
}

describe('pantalla de confirmación', () => {
  it('muestra el saldo resultante y llama a confirmar', async () => {
    const onConfirmar = vi.fn()
    render(<ConfirmacionGasto propuesta={propuesta} onConfirmar={onConfirmar} />)

    expect(screen.getByText('$ 5.500.000,00')).toBeInTheDocument()
    expect(screen.getByText('TRA · Transporte')).toBeInTheDocument()
    expect(screen.getByText(/campos con confianza baja/i)).toBeInTheDocument()

    await userEvent.click(
      screen.getByRole('button', { name: /confirmar gasto/i }),
    )

    expect(onConfirmar).toHaveBeenCalledTimes(1)
  })

  it('traduce SOBRE_EJECUCION y muestra el saldo disponible', () => {
    const error = {
      codigo: 'SOBRE_EJECUCION',
      detail: 'El gasto dejaría el saldo del rubro por debajo de cero.',
    }
    render(
      <ConfirmacionGasto
        propuesta={propuesta}
        error={error}
        saldoDisponible="2100000.00"
        onConfirmar={() => {}}
      />,
    )

    const alerta = screen.getByRole('alert')
    expect(alerta).toHaveTextContent(
      'El gasto dejaría el saldo del rubro por debajo de cero.',
    )
    expect(alerta).toHaveTextContent('Saldo disponible: $ 2.100.000,00.')
    expect(alerta).toHaveTextContent('Código: SOBRE_EJECUCION')
  })

  it('no agrega saldo disponible a un error que no lo amerita', () => {
    expect(
      mensajeDeError({ codigo: 'FUERA_DE_VIGENCIA' }, '100.00'),
    ).toBe('La fecha del soporte está fuera de la vigencia del convenio.')
  })
})
