from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter
from PySide6.QtCore import (
    QDate,
    QElapsedTimer,
    QPropertyAnimation,
    QSettings,
    Qt,
    QTimer,
)
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSizePolicy,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from database.database import get_concerts, get_trips
from database.statistics import (
    compute_institution_statistics,
    compute_monthly_statistics,
    compute_statistics,
)

from .ConcertTableModel import ConcertTableModel
from .MultiSelectComboBox import MultiSelectComboBox


class DashboardPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 36, 40, 36)
        layout.setSpacing(20)

        heading = QLabel("Dashboard")
        heading.setObjectName("pageHeading")

        layout.addWidget(heading)

        self.concerts = []

        ### Filters ###

        # Retrieve data
        self.concert_records = get_concerts()
        self.all_concerts = [concert for _, concert in self.concert_records]
        self.trip_records = get_trips()

        current_year = QDate.currentDate().year()

        self.years = sorted(
            {concert.date[:4] for concert in self.all_concerts}, reverse=True
        )

        if current_year not in self.years:
            self.years.insert(0, current_year)

        self.month_names = [
            "Gennaio",
            "Febbraio",
            "Marzo",
            "Aprile",
            "Maggio",
            "Giugno",
            "Luglio",
            "Agosto",
            "Settembre",
            "Ottobre",
            "Novembre",
            "Dicembre",
        ]

        ## Setup filters
        filters_label = QLabel("Filtri")
        filters_label.setObjectName("dashboardSectionHeading")

        filters_layout = QHBoxLayout()
        filters_layout.setSpacing(14)

        self.year_filter = MultiSelectComboBox()
        self.year_filter.search_edit.setPlaceholderText("Cerca anno...")

        self.month_filter = MultiSelectComboBox()
        self.month_filter.search_edit.setPlaceholderText("Cerca mese...")

        self.city_filter = MultiSelectComboBox()
        self.city_filter.search_edit.setPlaceholderText("Cerca luogo...")

        self.typology_filter = MultiSelectComboBox()
        self.typology_filter.search_edit.setPlaceholderText("Cerca tipologia...")

        self.institution_filter = MultiSelectComboBox()
        self.institution_filter.search_edit.setPlaceholderText("Cerca istituzione...")

        self.refresh_filter_options()
        self.year_filter.set_selected_values([str(QDate.currentDate().year())])

        filters_layout.addWidget(self.year_filter, 1)
        filters_layout.addWidget(self.month_filter, 1)
        filters_layout.addWidget(self.city_filter, 1)
        filters_layout.addWidget(self.typology_filter, 1)
        filters_layout.addWidget(self.institution_filter, 2)

        # Reset filters button
        self.reset_filters_button = QPushButton("Reset")
        self.reset_filters_button.setToolTip("Ctrl+R")
        self.reset_filters_button.clicked.connect(self.reset_filters)

        filters_layout.addWidget(self.reset_filters_button, 0)

        filters_container_layout = QVBoxLayout()
        filters_container_layout.setSpacing(8)
        filters_container_layout.setContentsMargins(0, 0, 0, 0)
        filters_container_layout.addWidget(filters_label)
        filters_container_layout.addLayout(filters_layout)

        self.filters_container = QWidget()
        self.filters_container.setLayout(filters_container_layout)

        ## Filters connection
        self.year_filter.selectionChanged.connect(
            lambda values: self.update_filters(excluded_filter="years")
        )
        self.month_filter.selectionChanged.connect(
            lambda values: self.update_filters(excluded_filter="months")
        )
        self.city_filter.selectionChanged.connect(
            lambda values: self.update_filters(excluded_filter="cities")
        )
        self.typology_filter.selectionChanged.connect(
            lambda values: self.update_filters(excluded_filter="typologies")
        )
        self.institution_filter.selectionChanged.connect(
            lambda values: self.update_filters(excluded_filter="institutions")
        )

        ### Statistics ###
        statistics_heading = QLabel("Riepilogo")
        statistics_heading.setObjectName("dashboardSectionHeading")

        self.settings = QSettings()

        self.include_trips_checkbox = QCheckBox("Includi trasferte")
        self.include_trips_checkbox.setChecked(
            self.settings.value("dashboard/include_trips", False, type=bool)
        )
        self.include_trips_checkbox.toggled.connect(self.toggle_trip_expenses)

        statistics_header_layout = QHBoxLayout()
        statistics_header_layout.setSpacing(8)
        statistics_header_layout.addWidget(statistics_heading)
        statistics_header_layout.addStretch()
        statistics_header_layout.addWidget(self.include_trips_checkbox)

        self.statistics_layout = QHBoxLayout()
        self.statistics_layout.setSpacing(16)

        self._subtitle_animations = {}

        event_card, self.event_count_value, _ = self.create_stat_card("Concerti")
        total_card, self.total_price_value, self.trip_expenses_value = (
            self.create_stat_card("Spesa totale")
        )
        average_card, self.average_price_value, _ = self.create_stat_card("Spesa media")

        self.stat_cards = [event_card, total_card, average_card]

        self.statistics_layout.addWidget(event_card)
        self.statistics_layout.addWidget(total_card)
        self.statistics_layout.addWidget(average_card)

        statistics_container_layout = QVBoxLayout()
        statistics_container_layout.setSpacing(8)
        statistics_container_layout.setContentsMargins(0, 0, 0, 0)
        statistics_container_layout.addLayout(statistics_header_layout)
        statistics_container_layout.addLayout(self.statistics_layout)

        self.statistics_container = QWidget()
        self.statistics_container.setLayout(statistics_container_layout)

        self.update_stat_card_height(self.include_trips_checkbox.isChecked())

        ### Charts ###
        charts_layout = QHBoxLayout()
        charts_layout.setContentsMargins(0, 0, 0, 0)
        charts_layout.setSpacing(14)

        monthly_card, self.monthly_figure, self.monthly_ax, self.monthly_canvas = (
            self.create_chart_card("Spesa mensile")
        )
        (
            institution_card,
            self.institution_figure,
            self.institution_ax,
            self.institution_canvas,
        ) = self.create_chart_card("Concerti per istituzione")

        charts_layout.addWidget(monthly_card, 1)
        charts_layout.addWidget(institution_card, 1)

        self.charts_container = QWidget()
        self.charts_container.setLayout(charts_layout)

        ### Table ###
        table_label = QLabel("Ultimi 20 concerti")
        table_label.setObjectName("dashboardSectionHeading")

        # Latest concerts
        self.table = QTableView()
        self.model = ConcertTableModel([])
        self.table.setModel(self.model)

        # Hide program and comment
        self.table.setColumnHidden(7, True)
        self.table.setColumnHidden(8, True)

        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)

        # Header
        header = self.table.horizontalHeader()

        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setStretchLastSection(False)
        header.setMinimumSectionSize(50)

        self.table.setHorizontalScrollMode(QTableView.ScrollMode.ScrollPerPixel)
        self.table.setVerticalScrollMode(QTableView.ScrollMode.ScrollPerPixel)

        self.table.setMinimumHeight(
            header.sizeHint().height()
            + 2 * self.table.frameWidth()
            + 2 * self.table.verticalHeader().defaultSectionSize()
        )

        self._columns_initialized = False

        table_container = QVBoxLayout()
        table_container.setSpacing(8)
        table_container.setContentsMargins(0, 0, 0, 0)
        table_container.addWidget(table_label)
        table_container.addWidget(self.table)

        ### Layout ###
        layout.addWidget(self.filters_container)
        layout.addWidget(self.statistics_container)
        layout.addWidget(self.charts_container)
        layout.addLayout(table_container)

        self.update_filters()

        # Ensure the minimum width includes all dashboard setions
        layout.activate()
        self.setMinimumWidth(layout.minimumSize().width())

    @staticmethod
    def normalize_institutions(institution):
        if institution and institution.strip():
            return institution.strip()

        return "Non specificata"

    ### Geometry ###
    def update_section_heihgts(self):
        sections = (
            self.filters_container,
            self.charts_container,
        )

        # Make sure Qt has calculated the layouts
        self.ensurePolished()
        self.layout().activate()

        for section in sections:
            section.ensurePolished()
            section.layout().activate()

            section.setFixedHeight(section.sizeHint().height())

        # Update the main window minimum height
        window = self.window()
        if hasattr(window, "update_window_minimum_size"):
            window.update_window_minimum_size()

    def update_section_width(self):
        self.ensurePolished()

        # Calculate the minimum width of each section
        for section in (
            self.filters_container,
            self.statistics_container,
            self.charts_container,
        ):
            section.ensurePolished()
            section.layout().activate()

        self.layout().activate()

        # The main layout must account for all its contents
        minimum_width = self.layout().minimumSize().width()

        self.setMinimumWidth(minimum_width)

        window = self.window()
        if hasattr(window, "update_window_minimum_size"):
            window.update_window_minimum_size()

    def showEvent(self, event):
        super().showEvent(event)

        if not self._columns_initialized:
            QTimer.singleShot(0, self.adjust_column_width)
            self._columns_initialized = True

        QTimer.singleShot(0, self.update_section_heihgts)
        QTimer.singleShot(0, self.update_section_width)

    def adjust_column_width(self):
        # Resize only the first six visible columns
        for column in range(7):
            self.table.resizeColumnToContents(column)

        # Distribute the remaining space among the first six columns
        available_width = self.table.viewport().width()
        used_width = sum(self.table.columnWidth(column) for column in range(7))
        remaining_width = available_width - used_width

        if remaining_width > 0:
            extra_width = remaining_width // 3

            for column in (2, 3):
                self.table.setColumnWidth(
                    column, self.table.columnWidth(column) + extra_width * (column - 1)
                )

    ### Filters ###
    def get_selected_filters(self):
        return {
            "years": {year for year in self.year_filter.selected_values()},
            "months": {
                self.month_names.index(month) + 1
                for month in self.month_filter.selected_values()
            },
            "cities": set(self.city_filter.selected_values()),
            "typologies": set(self.typology_filter.selected_values()),
            "institutions": set(self.institution_filter.selected_values()),
        }

    def concert_matches_filters(self, concert, filters, excluded=None):
        date = concert.date or ""

        if (
            excluded != "years"
            and filters["years"]
            and (not date or date[:4] not in filters["years"])
        ):
            return False

        if (
            excluded != "months"
            and filters["months"]
            and (not date or int(date[5:7]) not in filters["months"])
        ):
            return False

        city = concert.city or ""
        if excluded != "cities" and filters["cities"] and city not in filters["cities"]:
            return False

        if (
            excluded != "typologies"
            and filters["typologies"]
            and (concert.typology or "") not in filters["typologies"]
        ):
            return False

        institution = (
            concert.institution.strip()
            if concert.institution and concert.institution.strip()
            else "Non specificata"
        )
        return not (
            excluded != "institutions"
            and filters["institutions"]
            and institution not in filters["institutions"]
        )

    def refresh_filter_options(self, excluded_filter=None):
        filters = self.get_selected_filters()

        available = {
            "years": set(),
            "months": set(),
            "cities": set(),
            "typologies": set(),
            "institutions": set(),
        }

        # Always include current year
        available["years"].add(str(QDate.currentDate().year()))

        for concert in self.all_concerts:
            date = concert.date or ""

            for key, value in available.items():
                if not self.concert_matches_filters(concert, filters, excluded=key):
                    continue

                if key == "years" and date:
                    value.add(date[:4])

                elif key == "months" and date:
                    month = int(date[5:7])
                    value.add(self.month_names[month - 1])

                elif key == "cities" and concert.city and concert.city.strip():
                    value.add(concert.city.strip())

                elif key == "typologies" and concert.typology:
                    value.add(concert.typology)

                elif key == "institutions":
                    institution = (concert.institution or "").strip()
                    value.add(institution or "Non specificata")

        # Just update filters different from the one which has been modified
        if excluded_filter != "years":
            self.year_filter.set_options(available["years"], reverse=True)

        if excluded_filter != "months":
            self.month_filter.set_options(
                [month for month in self.month_names if month in available["months"]],
                sort=False,
            )

        if excluded_filter != "cities":
            self.city_filter.set_options(available["cities"])

        if excluded_filter != "typologies":
            self.typology_filter.set_options(available["typologies"])

        if excluded_filter != "institutions":
            self.institution_filter.set_options(available["institutions"])

    def refresh_data(self):
        # Reload all concerts
        self.concert_records = get_concerts()
        self.all_concerts = [concert for _, concert in self.concert_records]
        # Reload all trips
        self.trip_records = get_trips()

        # Refresh available filter options
        self.refresh_filter_options()

        # Apply all filters
        self.update_filters()

    def refresh_institution_options(self):
        selected_year = self.year_combo.currentData()
        selected_month = self.month_combo.currentData()

        if selected_year is not None:
            selected_year = str(selected_year)

        available_institutions = set()

        for concert in self.all_concerts:
            if selected_year is not None and concert.date[:4] != selected_year:
                continue

            if selected_month is not None and int(concert.date[5:7]) != selected_month:
                continue

            institution = self.normalize_institutions(concert.institution)

            available_institutions.add(institution)

        self.institution_filter.set_options(available_institutions)

    def update_filters(self, excluded_filter=None):
        filters = self.get_selected_filters()

        if not filters["years"]:
            self.filtered_concerts = []
            self.filtered_records = []
        else:
            self.filtered_concerts = [
                concert
                for concert in self.all_concerts
                if self.concert_matches_filters(concert, filters)
            ]

            self.filtered_records = [
                record
                for record in self.concert_records
                if record[1] in self.filtered_concerts
            ]

        self.refresh_filter_options(excluded_filter=excluded_filter)

        # Enable trips only when no non-year filters are active
        self.include_trips_checkbox.setEnabled(not self.has_active_filters())
        if self.has_active_filters() and self.include_trips_checkbox.isChecked():
            self.include_trips_checkbox.setChecked(False)

        # Update latest concerts table
        filtered_records = [
            (concert_id, concert)
            for concert_id, concert in self.concert_records
            if concert in self.filtered_concerts
        ]

        self.concerts = sorted(
            filtered_records, key=lambda record: record[1].date, reverse=True
        )[:20]

        self.model.set_concerts(self.concerts)

        # Update statistics and charts
        self.update_statistics()
        self.update_monthly_chart()
        self.update_institution_chart()

    def has_active_filters(self):
        return any(
            combo.selected_values()
            for combo in (
                # self.year_filter is deliberately excluded
                self.month_filter,
                # self.city_filter is deliberately excluded
                self.institution_filter,
                self.typology_filter,
            )
        )

    def reset_filters(self):
        self.year_filter.set_selected_values([str(QDate.currentDate().year())])
        self.year_filter.clear_search()
        self.month_filter.clear()
        self.city_filter.clear()
        self.typology_filter.clear()
        self.institution_filter.clear()

        self.update_filters()

    ### Statistics ###
    def update_statistics(self):
        statistics = compute_statistics(self.filtered_concerts)

        today = QDate.currentDate().toString("yyyy-MM-dd")
        selected_years = self.year_filter.selected_values()
        selected_locations = self.city_filter.selected_values()

        started_trips = [
            (trip, total, complete)
            for _, trip, total, complete in self.trip_records
            if trip.start_date <= today
            and (not selected_years or trip.start_date[:4] in selected_years)
            and (not selected_locations or trip.location in selected_locations)
        ]

        trip_total = sum(total for _, total, _ in started_trips)

        incomplete = any(not complete for _, _, complete in started_trips)

        total_price = statistics["total_price"]

        if self.include_trips_checkbox.isChecked():
            trip_text = f"di cui trasferte: {trip_total:,.2f} €"
            if incomplete:
                trip_text += " (non completo)"

            self.trip_expenses_value.setText(trip_text)
            self.trip_expenses_value.show()
            total_price += trip_total
        else:
            self.trip_expenses_value.hide()

        self.event_count_value.setText(str(statistics["event_count"]))
        self.total_price_value.setText(f"{total_price:,.2f} €")

        average_price = statistics["average_price"]

        if average_price is None:
            self.average_price_value.setText("—")
        else:
            self.average_price_value.setText(f"{average_price:,.2f} €")

    def toggle_trip_expenses(self, checked):
        self.settings.setValue("dashboard/include_trips", checked)
        self.update_stat_card_height(checked)
        self.update_statistics()

    def create_stat_card(self, title):
        card = QFrame()
        card.setObjectName("statCard")

        card.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 12, 16, 12)
        card_layout.setSpacing(6)

        title_label = QLabel(title)
        title_label.setObjectName("statTitle")
        title_label.setFixedHeight(18)

        value_label = QLabel("—")
        value_label.setObjectName("statValue")
        value_label.setFixedHeight(34)

        subtitle_label = QLabel()
        subtitle_label.setObjectName("statSubtitle")
        subtitle_label.setFixedHeight(18)

        opacity_effect = QGraphicsOpacityEffect(subtitle_label)
        subtitle_label.setGraphicsEffect(opacity_effect)
        opacity_effect.setOpacity(0)

        card_layout.addWidget(title_label, 0, Qt.AlignmentFlag.AlignTop)
        card_layout.addWidget(value_label, 0, Qt.AlignmentFlag.AlignTop)
        card_layout.addWidget(subtitle_label, 0, Qt.AlignmentFlag.AlignTop)
        card_layout.addStretch()

        return card, value_label, subtitle_label

    def update_stat_card_height(self, checked):
        for card in self.stat_cards:
            subtitle = card.findChild(QLabel, "statSubtitle")
            opacity_effect = subtitle.graphicsEffect()

            if hasattr(self, "_subtitle_animations"):
                animation = self._subtitle_animations.get(subtitle)
                if animation:
                    animation.stop()
                    animation.deleteLater()

            subtitle.setVisible(checked)

            animation = QPropertyAnimation(opacity_effect, b"opacity", self)
            animation.setDuration(200)
            animation.setStartValue(opacity_effect.opacity())
            animation.setEndValue(1.0 if checked else 0.0)

            self._subtitle_animations[subtitle] = animation

            if checked:
                animation.start()
            else:
                animation.finished.connect(
                    lambda label=subtitle: label.setVisible(False)
                )
                animation.start()

            card.layout().invalidate()
            card.updateGeometry()

        self.statistics_layout.invalidate()
        self.statistics_layout.activate()

        self.statistics_container.layout().invalidate()
        self.statistics_container.layout().activate()
        self.statistics_container.updateGeometry()

        self.layout().invalidate()
        self.layout().activate()

    ### Charts ###
    def create_chart_card(self, title):
        card = QFrame()
        card.setObjectName("chartCard")

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 12, 16, 12)
        card_layout.setSpacing(10)

        title_label = QLabel(title)
        title_label.setObjectName("chartTitle")
        card_layout.addWidget(title_label)

        figure = Figure(figsize=(6, 3.5), dpi=100)
        figure.patch.set_alpha(0)

        ax = figure.add_subplot(111)
        ax.set_facecolor("none")

        canvas = FigureCanvasQTAgg(figure)
        canvas.setMinimumSize(320, 320)
        canvas.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )
        canvas.setStyleSheet("background: transparent;")
        canvas.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        canvas.setAutoFillBackground(False)

        card_layout.addWidget(canvas, 1)

        card.setMinimumWidth(352)

        return card, figure, ax, canvas

    def update_monthly_chart(self):
        self._stop_chart_animation("monthly_animation_timer")

        self.monthly_ax.clear()

        statistics = compute_monthly_statistics(self.filtered_concerts)

        ax = self.monthly_ax

        text_color = self.palette().color(QPalette.ColorRole.Text).name()

        if not statistics:
            ax.set_axis_off()
            ax.set_position([0, 0, 1, 1])
            ax.text(
                0.5,
                0.5,
                "Nessun dato disponibile",
                ha="center",
                va="center",
                color=text_color,
                fontsize=12,
                transform=ax.transAxes,
            )
            self.monthly_canvas.draw_idle()
            return

        ax.set_axis_on()

        months = list(statistics.keys())
        values = list(statistics.values())

        month_names = [
            "Gen",
            "Feb",
            "Mar",
            "Apr",
            "Mag",
            "Giu",
            "Lug",
            "Ago",
            "Set",
            "Ott",
            "Nov",
            "Dic",
        ]

        labels = [f"{month_names[int(month[5:7]) - 1]} {month[:4]}" for month in months]

        accent = self.palette().color(QPalette.ColorRole.Highlight).name()

        bars = ax.bar(
            labels,
            [0] * len(values),
            color=accent,
            width=0.65,
            zorder=3,
        )

        # Labels above each bar
        annotations = []
        for bar, value in zip(bars, values):
            annotation = ax.annotate(
                f"{value:,.0f} €",
                xy=(
                    bar.get_x() + bar.get_width() / 2,
                    0,
                ),
                xytext=(0, 7),
                textcoords="offset points",
                ha="center",
                va="bottom",
                color=text_color,
                fontsize=9,
            )
            annotations.append(annotation)

        ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:,.0f} €"))

        ax.tick_params(
            axis="x",
            labelrotation=45,
        )

        for label in ax.get_xticklabels():
            label.set_ha("right")

        self.style_chart_axes(ax)

        ax.grid(axis="x", visible=False)

        ax.margins(y=0.20)  # Space for labels above bars

        self.monthly_figure.subplots_adjust(
            left=0.12,
            right=0.97,
            top=0.90,
            bottom=0.25,
        )

        max_value = max(values, default=0)
        ax.set_ylim(0, max_value * 1.25 if max_value > 0 else 1)

        def animate(progress):
            for bar, annotation, value in zip(
                bars,
                annotations,
                values,
            ):
                height = value * progress

                bar.set_height(height)

                annotation.xy = (
                    bar.get_x() + bar.get_width() / 2,
                    height,
                )

            self.monthly_canvas.draw_idle()

        self._animate_chart("monthly_animation_timer", animate)

    def update_institution_chart(self):
        self._stop_chart_animation("institution_animation_timer")

        self.institution_ax.clear()

        statistics = compute_institution_statistics(self.filtered_concerts)

        ax = self.institution_ax

        text_color = self.palette().color(QPalette.ColorRole.Text).name()

        if not statistics:
            ax.set_axis_off()
            ax.set_position([0, 0, 1, 1])
            ax.text(
                0.5,
                0.5,
                "Nessun dato disponibile",
                ha="center",
                va="center",
                color=text_color,
                fontsize=12,
                transform=ax.transAxes,
            )
            self.institution_canvas.draw_idle()
            return

        ax.set_axis_on()

        sorted_statistics = sorted(
            statistics.items(),
            key=lambda item: item[1],
            reverse=True,
        )

        labels = []
        values = []

        for institution, count in sorted_statistics[:6]:
            labels.append(institution)
            values.append(count)

        other_count = sum(count for _, count in sorted_statistics[6:])

        if other_count:
            labels.append("Altre")
            values.append(other_count)

        colors = [
            "#7898B8",  # Blu polvere
            "#8DAF9B",  # Verde salvia
            "#C58F82",  # Terracotta
            "#A69ABB",  # Lavanda
            "#C5AD78",  # Ocra
            "#78AAA9",  # Turchese
            "#C18F9F",  # Rosa antico
        ][: len(values)]

        wedges, _, autotexts = ax.pie(
            values,
            colors=colors,
            startangle=90,
            counterclock=False,
            radius=0.95,
            autopct=lambda pct: f"{pct:.0f}%" if pct >= 5 else "",
            pctdistance=0.78,
            wedgeprops={
                "width": 0.38,
                "edgecolor": "none",
            },
            textprops={
                "fontsize": 10,
                "color": text_color,
                "fontweight": "bold",
            },
        )

        for artist in [*wedges, *autotexts]:
            artist.set_alpha(0)

        ax.set_position([0.02, 0.08, 0.55, 0.84])

        legend = ax.legend(
            wedges,
            [f"{label} ({value})" for label, value in zip(labels, values)],
            loc="center left",
            bbox_to_anchor=(1.05, 0.5),
            frameon=False,
            fontsize=10,
            labelspacing=1.5,
            handlelength=1.5,
            handletextpad=0.8,
            borderaxespad=0,
        )

        for handle in legend.get_patches():
            handle.set_alpha(1)

        for text in legend.get_texts():
            text.set_color(text_color)

        def animate(progress):
            for artist in [*wedges, *autotexts]:
                artist.set_alpha(progress)

            self.institution_canvas.draw_idle()

        self._animate_chart("institution_animation_times", animate)

    def style_chart_axes(self, ax):
        dark_mode = self.palette().color(QPalette.ColorRole.Window).lightness() < 128

        if dark_mode:
            text_color = "#dedede"
            grid_color = "#596273"
        else:
            text_color = "#454545"
            grid_color = "#a0a0a0"

        for spine in ax.spines.values():
            spine.set_visible(False)

        ax.tick_params(
            axis="both",
            colors=text_color,
            labelsize=10,
            length=0,
            pad=8,
        )

        ax.yaxis.grid(True, color=grid_color, alpha=0.4, linewidth=0.8)

        ax.xaxis.grid(False)
        ax.set_axisbelow(True)

    def _stop_chart_animation(self, timer_name):
        timer = getattr(self, timer_name, None)

        if timer is not None:
            timer.stop()
            timer.deleteLater()
            setattr(self, timer_name, None)

    def _animate_chart(self, timer_name, update_callback):
        self._stop_chart_animation(timer_name)

        timer = QTimer(self)
        elapsed = QElapsedTimer()
        elapsed.start()

        duration = 400

        def update():
            progress = min(elapsed.elapsed() / duration, 1.0)

            # Ease out cubic
            eased = 1 - (1 - progress) ** 3

            update_callback(eased)

            if progress >= 1:
                timer.stop()
                timer.deleteLater()
                setattr(self, timer_name, None)

        setattr(self, timer_name, timer)

        timer.timeout.connect(update)
        timer.start(16)

        update()
