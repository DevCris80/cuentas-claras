from datetime import date, datetime
from zoneinfo import ZoneInfo


def hoy_en_colombia() -> date:
    """La fecha de hoy en Colombia, no la del reloj del servidor (que suele estar en UTC).

    De noche en Colombia ya es mañana en UTC: una fecha de corte un día adelantada dejaría
    fuera del saldo los `Movimiento`s de hoy.
    """
    return datetime.now(ZoneInfo("America/Bogota")).date()
