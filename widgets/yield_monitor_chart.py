###TAỌ CHART CHO CÁC MÃ LỖI TỪNG THIẾT BỊ
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
class YieldMonitorChart(FigureCanvasQTAgg):
    def __init__(self):

        self.fig = Figure(
            figsize=(12, 4)
        )

        super().__init__(self.fig)

    def plot_data(
            self,
            data,
            error_codes
    ):

        self.fig.clear()

        if not data:
            self.draw()
            return

        ax1 = self.fig.add_subplot(111)

        # ====================================
        # X Axis
        # ====================================

        dates = [
            row[0]
            for row in data
        ]

        in_qty = [
            float(row[1])
            for row in data
        ]

        cum_yield = [
            float(row[2])
            for row in data
        ]

        # ====================================
        # Lấy danh sách error code
        # ==================================

        # ====================================
        # AREA CHART (IN)
        # ====================================

        ax1.fill_between(
            dates,
            in_qty,
            alpha=0.20,
            label="In",
            zorder=1
        )

        # ====================================
        # STACK BAR ERROR CODE
        # ====================================

        bottom = [0] * len(dates)

        for code in error_codes:
            idx = error_codes.index(code) + 3

            values = [
                float(row[idx])
                for row in data
            ]

            ax1.bar(
                dates,
                values,
                bottom=bottom,
                width=0.40,
                label=code,
                zorder=2
            )

            bottom = [
                b + v
                for b, v in zip(bottom, values)
            ]

        # ====================================
        # YIELD LINE
        # ====================================

        ax2 = ax1.twinx()

        ax2.plot(
            dates,
            cum_yield,
            marker="o",
            linewidth=2,
            label="Cum Yield",
            zorder=5
        )

        # ====================================
        # Yield label
        # ====================================

        for x, y in zip(
                dates,
                cum_yield
        ):
            ax2.text(
                x,
                y + 0.15,
                f"{y:.2f}%",
                ha="center",
                fontsize=8
            )

        # ====================================
        # Axis
        # ====================================

        ax2.set_ylim(
            min(cum_yield) - 1,
            100.2
        )

        ax2.set_ylabel(
            "Yield (%)"
        )

        ax1.set_title(
            "Yield Monitoring",
            fontsize=14,
            fontweight="bold"
        )

        ax1.grid(
            axis="y",
            linestyle="--",
            alpha=0.4
        )

        # ====================================
        # Legend
        # ====================================

        h1, l1 = ax1.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()

        ax1.legend(
            h1 + h2,
            l1 + l2,
            loc="upper center",
            bbox_to_anchor=(0.5, 1.10),
            ncol=len(error_codes) + 2,
            frameon=False
        )

        self.fig.tight_layout()

        self.draw()