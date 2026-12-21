(function () {
    const activityBreakdownElement = document.getElementById(
        "activity-breakdown-data"
    );

    const activityTrendsElement = document.getElementById(
        "activity-trends-data"
    );

    const observationBreakdownElement = document.getElementById(
        "observation-breakdown-data"
    );

    const observationTrendsElement = document.getElementById(
        "observation-trends-data"
    );

    const measurementHistoryElement = document.getElementById(
        "measurement-history-data"
    );

    const trendSettingsElement = document.getElementById(
        "analytics-trend-settings"
    );

    const activityBreakdown = activityBreakdownElement
        ? JSON.parse(activityBreakdownElement.textContent)
        : [];

    const activityTrends = activityTrendsElement
        ? JSON.parse(activityTrendsElement.textContent)
        : [];

    const observationBreakdown = observationBreakdownElement
        ? JSON.parse(observationBreakdownElement.textContent)
        : [];

    const observationTrends = observationTrendsElement
        ? JSON.parse(observationTrendsElement.textContent)
        : [];

    const measurementHistory = measurementHistoryElement
        ? JSON.parse(measurementHistoryElement.textContent)
        : [];

    const trendSettings = trendSettingsElement
        ? JSON.parse(trendSettingsElement.textContent)
        : { interval: "month", dateRange: "all_time" };

    const trendInterval = trendSettings.interval;

    const chartFontColor = "#52665a";
    const chartGridColor = "rgba(0, 0, 0, 0)";

    const subcategoryColors = [
        "#587565",
        "#83a18c",
        "#b2c7ad",
        "#d5b779",
        "#a7a0c4",
        "#d28f83",
        "#78a6ad",
        "#b4a18b",
        "#8d9cba",
        "#a5b7a0"
    ];

    function getTrendLabel(value) {
        if (!value) {
            return "";
        }

        if (trendInterval === "day") {
            const date = new Date(`${value}T12:00:00`);

            return date.toLocaleDateString("en-US", {
                month: "short",
                day: "numeric"
            });
        }

        if (trendInterval === "week") {
            const parts = value.split("-");
            const year = Number(parts[0]);
            const week = Number(parts[1]);

            return `Week ${week}, ${year}`;
        }

        if (trendInterval === "quarter") {
            return value.replace("-", " ");
        }

        const parts = value.split("-");
        const date = new Date(
            Number(parts[0]),
            Number(parts[1]) - 1,
            1
        );

        return date.toLocaleDateString("en-US", {
            month: "short",
            year: "numeric"
        });
    }

    function parseRatingLabels(labels) {
        if (!labels) {
            return [];
        }

        try {
            const parsedLabels = JSON.parse(labels);
            return Array.isArray(parsedLabels) ? parsedLabels : [];
        } catch {
            return [];
        }
    }

    function groupMeasurements(records) {
        const groups = new Map();

        records.forEach(record => {
            const ratingLabels = parseRatingLabels(record.rating_labels);

            const groupKey = JSON.stringify([
                record.record_type,
                record.pet_id,
                record.definition_id,
                record.measurement_type,
                record.unit,
                ratingLabels
            ]);

            if (!groups.has(groupKey)) {
                groups.set(groupKey, {
                    recordType: record.record_type,
                    petId: record.pet_id,
                    petName: record.pet_name,
                    definitionId: record.definition_id,
                    measurementName: record.measurement_name,
                    measurementType: record.measurement_type,
                    unit: record.unit,
                    ratingLabels: ratingLabels,
                    records: []
                });
            }

            const group = groups.get(groupKey);

            if (
                !group.records.length ||
                record.record_date >= group.records[0].record_date
            ) {
                group.measurementName = record.measurement_name;
            }

            group.records.push(record);
        });

        return Array.from(groups.values());
    }

    const groupedMeasurements = groupMeasurements(measurementHistory);

    const activityMeasurementGroups = groupedMeasurements.filter(
        group => group.recordType === "Activity"
    );

    const wellnessMeasurementGroups = groupedMeasurements.filter(
        group => group.recordType === "Observation"
    );

    function formatMeasurementValue(group, record) {
        if (group.measurementType === "numeric") {
            return `${record.numeric_value ?? "Not recorded"}${group.unit ? " " + group.unit : ""}`;
        }

        return group.ratingLabels[
            Number(record.rating_value) - 1
        ] ?? record.rating_value;
    }

    function renderMeasurementGroups(groups, containerId) {
        const container = document.getElementById(containerId);

        if (!container) {
            return;
        }

        container.innerHTML = "";

        if (groups.length === 0) {
            container.innerHTML = `
                <div class="col-12">
                    <div class="text-center py-4">
                        <i class="bi bi-clipboard2-data text-muted"
                           style="font-size: 6rem;"
                           aria-hidden="true"></i>
                        <p class="text-muted small mt-2 mb-0">
                            No custom measurements have been recorded here yet.
                        </p>
                    </div>
                </div>
            `;
            return;
        }

        groups.forEach((group, index) => {
            const records = [...group.records].sort(
                (a, b) => a.record_date.localeCompare(b.record_date)
            );

            const cardColumn = document.createElement("div");
            cardColumn.className = "col-lg-6";

            const card = document.createElement("div");
            card.className = "pet-card h-100 p-4";

            const heading = document.createElement("h4");
            heading.className = "h5 section-title mb-1";
            heading.textContent = group.measurementName;

            const subtitle = document.createElement("p");
            subtitle.className = "text-muted small mb-3";
            subtitle.textContent = group.petName;

            card.appendChild(heading);
            card.appendChild(subtitle);

            if (records.length < 2) {
                const record = records[0];

                const value = formatMeasurementValue(group, record);

                const summary = document.createElement("p");
                summary.className = "h4 section-title mb-1";
                summary.textContent = value;

                const date = document.createElement("p");
                date.className = "text-muted small mb-2";
                date.textContent = `Recorded: ${record.record_date}`;

                const message = document.createElement("p");
                message.className = "text-muted small mb-0";
                message.textContent =
                    "Record this measurement again to see its trend over time.";

                card.appendChild(summary);
                card.appendChild(date);
                card.appendChild(message);
            } else {
                const chartContainer = document.createElement("div");
                chartContainer.style.position = "relative";
                chartContainer.style.height = "260px";

                const canvas = document.createElement("canvas");
                canvas.id = `measurement-chart-${index}-${containerId}`;

                chartContainer.appendChild(canvas);
                card.appendChild(chartContainer);

                const isNumeric = group.measurementType === "numeric";

                const labels = records.map(record => {
                    return record.measurement_label
                        ? `${record.record_date} (${record.measurement_label})`
                        : record.record_date;
                });

                const values = records.map(record =>
                    isNumeric
                        ? record.numeric_value
                        : record.rating_value
                );

                new Chart(canvas, {
                    type: "line",
                    data: {
                        labels: labels,
                        datasets: [{
                            label: group.measurementName,
                            data: values,
                            tension: 0.3,
                            fill: false,
                            borderColor: "#587565",
                            backgroundColor: "#587565"
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                display: false
                            }
                        },
                        scales: {
                            x: {
                                grid: {
                                    display: false
                                },
                                ticks: {
                                    color: chartFontColor
                                }
                            },
                            y: {
                                beginAtZero: isNumeric,
                                min: isNumeric ? undefined : 1,
                                max: isNumeric
                                    ? undefined
                                    : group.ratingLabels.length || 5,
                                ticks: {
                                    stepSize: isNumeric ? undefined : 1,
                                    color: chartFontColor,
                                    callback: value => {
                                        if (!isNumeric) {
                                            return group.ratingLabels[
                                                Number(value) - 1
                                            ] ?? value;
                                        }

                                        return value;
                                    }
                                },
                                grid: {
                                    display: false
                                },
                                title: {
                                    display: Boolean(group.unit),
                                    text: group.unit || ""
                                }
                            }
                        }
                    }
                });
            }

            cardColumn.appendChild(card);
            container.appendChild(cardColumn);
        });
    }

    function createActivityBreakdownChart() {
        const canvas = document.getElementById(
            "activity-breakdown-chart"
        );

        if (!canvas || activityBreakdown.length === 0) {
            return;
        }

        const categories = activityBreakdown.map(item => item.category);

        const subcategories = [
            ...new Set(
                activityBreakdown.flatMap(item =>
                    item.subcategories.map(subcategory =>
                        subcategory.subcategory
                    )
                )
            )
        ];

        const datasets = subcategories.map((subcategory, index) => ({
            label: subcategory,
            data: activityBreakdown.map(category => {
                const matchingSubcategory = category.subcategories.find(
                    item => item.subcategory === subcategory
                );

                return matchingSubcategory
                    ? matchingSubcategory.total
                    : 0;
            }),
            backgroundColor:
                subcategoryColors[index % subcategoryColors.length],
            borderRadius: 4,
            borderSkipped: false,
            barPercentage: 0.9,
            categoryPercentage: 0.9,
            maxBarThickness: 72,
            stack: "activities"
        }));

        new Chart(canvas, {
            type: "bar",
            data: {
                labels: categories,
                datasets: datasets
            },
            options: {
                indexAxis: "y",
                responsive: true,
                maintainAspectRatio: false,
                onClick: (event, elements, chart) => {
                    if (!elements.length) {
                        return;
                    }

                    const element = elements[0];
                    const category = chart.data.labels[element.index];
                    const subcategory =
                        chart.data.datasets[element.datasetIndex].label;

                    const params = new URLSearchParams(
                        window.location.search
                    );

                    params.set("activity_type", category);
                    params.set("subcategory", subcategory);

                    if (trendSettings.startDate) {
                        params.set("start_date", trendSettings.startDate);
                    }

                    if (trendSettings.endDate) {
                        params.set("end_date", trendSettings.endDate);
                    }

                    window.location.href =
                        `/activities?${params.toString()}`;
                },
                onHover: (event, elements) => {
                    event.native.target.style.cursor =
                        elements.length ? "pointer" : "default";
                },
                plugins: {
                    legend: {
                        display: true,
                        position: "bottom",
                        labels: {
                            color: chartFontColor,
                            usePointStyle: true,
                            padding: 16
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: context =>
                                `${context.dataset.label}: ${context.parsed.x}`
                        }
                    }
                },
                scales: {
                    x: {
                        stacked: true,
                        beginAtZero: true,
                        ticks: {
                            precision: 0,
                            color: chartFontColor
                        },
                        grid: {
                            display: false
                        }
                    },
                    y: {
                        stacked: true,
                        ticks: {
                            color: chartFontColor
                        },
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }
    

    function createObservationBreakdownChart() {
        const canvas = document.getElementById(
            "observation-breakdown-chart"
        );

        if (!canvas || observationBreakdown.length === 0) {
            return;
        }

        const categories = observationBreakdown.map(item => item.category);

        const subcategories = [
            ...new Set(
                observationBreakdown.flatMap(item =>
                    item.subcategories.map(subcategory =>
                        subcategory.subcategory
                    )
                )
            )
        ];

        const datasets = subcategories.map((subcategory, index) => ({
            label: subcategory,
            data: observationBreakdown.map(category => {
                const matchingSubcategory = category.subcategories.find(
                    item => item.subcategory === subcategory
                );

                return matchingSubcategory
                    ? matchingSubcategory.total
                    : 0;
            }),
            backgroundColor:
                subcategoryColors[index % subcategoryColors.length],
            borderRadius: 4,
            borderSkipped: false,
            barPercentage: 0.9,
            categoryPercentage: 0.9,
            maxBarThickness: 72,
            stack: "observations"
        }));

        new Chart(canvas, {
            type: "bar",
            data: {
                labels: categories,
                datasets: datasets
            },
            options: {
                indexAxis: "y",
                responsive: true,
                maintainAspectRatio: false,
                onClick: (event, elements, chart) => {
                    if (!elements.length) {
                        return;
                    }

                    const element = elements[0];
                    const category = chart.data.labels[element.index];
                    const subcategory =
                        chart.data.datasets[element.datasetIndex].label;

                    const params = new URLSearchParams(
                        window.location.search
                    );

                    params.set("observation_type", category);
                    params.set("subcategory", subcategory);

                    if (trendSettings.startDate) {
                        params.set("start_date", trendSettings.startDate);
                    }

                    if (trendSettings.endDate) {
                        params.set("end_date", trendSettings.endDate);
                    }

                    window.location.href =
                        `/observations?${params.toString()}`;
                },
                onHover: (event, elements) => {
                    event.native.target.style.cursor =
                        elements.length ? "pointer" : "default";
                },
                plugins: {
                    legend: {
                        display: true,
                        position: "bottom",
                        labels: {
                            color: chartFontColor,
                            usePointStyle: true,
                            padding: 16
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: context =>
                                `${context.dataset.label}: ${context.parsed.x}`
                        }
                    }
                },
                scales: {
                    x: {
                        stacked: true,
                        beginAtZero: true,
                        ticks: {
                            precision: 0,
                            color: chartFontColor
                        },
                        grid: {
                            display: false
                        }
                    },
                    y: {
                        stacked: true,
                        ticks: {
                            color: chartFontColor
                        },
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }
    
    function createTrendChart(canvasId, labels, values, datasetLabel) {
        const canvas = document.getElementById(canvasId);

        if (!canvas) {
            return;
        }

        new Chart(canvas, {
            type: "line",
            data: {
                labels: labels.map(getTrendLabel),
                datasets: [{
                    label: datasetLabel,
                    data: values,
                    tension: 0.3,
                    fill: false,
                    borderColor: "#587565",
                    backgroundColor: "#587565"
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: true,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    x: {
                        ticks: {
                            color: chartFontColor
                        },
                        grid: {
                            display: false
                        }
                    },
                    y: {
                        beginAtZero: true,
                        ticks: {
                            precision: 0,
                            color: chartFontColor
                        },
                        grid: {
                            display: false
                        }
                    }
                }
            }
        });
    }

    // Activity breakdown: stacked categories and subcategories
    createActivityBreakdownChart();

    // Activity trends
    createTrendChart(
        "activity-trends-chart",
        activityTrends.map(item => item.month),
        activityTrends.map(item => item.total),
        "Recorded Activities"
    );

    // Observation breakdown
    createObservationBreakdownChart();
    
    // Observation trends
    createTrendChart(
        "observation-trends-chart",
        observationTrends.map(item => item.month),
        observationTrends.map(item => item.total),
        "Recorded Wellness Observations"
    );

    renderMeasurementGroups(
        activityMeasurementGroups,
        "activity-measurement-charts"
    );

    renderMeasurementGroups(
        wellnessMeasurementGroups,
        "wellness-measurement-charts"
    );
})();
