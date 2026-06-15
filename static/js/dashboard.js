document.addEventListener('DOMContentLoaded', function() {
    // Check if chart elements exist before executing
    const pieCtx = document.getElementById('categoryPieChart');
    const lineCtx = document.getElementById('monthlyLineChart');
    const barCtx = document.getElementById('topCategoriesBarChart');

    if (!pieCtx && !lineCtx && !barCtx) return; // Not on dashboard page

    // Standard Category Theme Colors mapping to style.css badges
    const categoryColors = {
        'Food': '#fbbf24',          // Amber
        'Travel': '#38bdf8',        // Sky
        'Shopping': '#f472b6',      // Pink
        'Bills': '#f87171',         // Red
        'Entertainment': '#c084fc',  // Purple
        'Healthcare': '#34d399',     // Emerald
        'Education': '#818cf8',      // Indigo
        'Others': '#9ca3af',         // Gray
        'No Data': '#334155'
    };

    // Fetch chart data from API
    fetch('/api/dashboard-data')
        .then(response => response.json())
        .then(data => {
            const activeCurrency = data.currency_code || 'USD';
            const currencySymbols = {
                'USD': '$', 'EUR': '€', 'GBP': '£', 'INR': '₹', 'JPY': '¥',
                'CAD': 'C$', 'AUD': 'A$', 'CNY': '¥', 'SGD': 'S$', 'NZD': 'NZ$'
            };
            const activeSymbol = currencySymbols[activeCurrency] || '$';

            // 1. Doughnut Chart (Category-wise Expense Distribution)
            if (pieCtx) {
                const pieLabels = data.pie.labels;
                const pieData = data.pie.data;
                const pieBackgrounds = pieLabels.map(label => categoryColors[label] || '#6366f1');

                new Chart(pieCtx, {
                    type: 'pie',
                    data: {
                        labels: pieLabels,
                        datasets: [{
                            data: pieData,
                            backgroundColor: pieBackgrounds,
                            borderWidth: 2,
                            borderColor: '#131b2e',
                            hoverOffset: 4
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                position: 'right',
                                labels: {
                                    color: '#94a3b8',
                                    font: {
                                        family: 'Inter',
                                        size: 11
                                    },
                                    padding: 15
                                }
                            },
                            tooltip: {
                                callbacks: {
                                    label: function(context) {
                                        let label = context.label || '';
                                        if (label) label += ': ';
                                        if (context.parsed !== null) {
                                            label += new Intl.NumberFormat('en-US', { style: 'currency', currency: activeCurrency }).format(context.parsed);
                                        }
                                        return label;
                                    }
                                }
                            }
                        }
                    }
                });
            }

            // 2. Line Chart (Monthly Expense Trend)
            if (lineCtx) {
                const lineLabels = data.line.labels;
                const lineData = data.line.data;

                // Create gradient for under the line
                const ctx = lineCtx.getContext('2d');
                const gradient = ctx.createLinearGradient(0, 0, 0, 300);
                gradient.addColorStop(0, 'rgba(99, 102, 241, 0.35)');
                gradient.addColorStop(1, 'rgba(99, 102, 241, 0.0)');

                new Chart(lineCtx, {
                    type: 'line',
                    data: {
                        labels: lineLabels,
                        datasets: [{
                            label: 'Monthly Expenses',
                            data: lineData,
                            borderColor: '#6366f1',
                            borderWidth: 3,
                            backgroundColor: gradient,
                            fill: true,
                            tension: 0.35,
                            pointBackgroundColor: '#818cf8',
                            pointBorderColor: '#131b2e',
                            pointBorderWidth: 2,
                            pointRadius: 5,
                            pointHoverRadius: 7
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                display: false
                            },
                            tooltip: {
                                callbacks: {
                                    label: function(context) {
                                        return new Intl.NumberFormat('en-US', { style: 'currency', currency: activeCurrency }).format(context.parsed.y);
                                    }
                                }
                            }
                        },
                        scales: {
                            x: {
                                grid: {
                                    display: false
                                },
                                ticks: {
                                    color: '#94a3b8',
                                    font: { family: 'Inter' }
                                }
                            },
                            y: {
                                grid: {
                                    color: 'rgba(255, 255, 255, 0.05)',
                                    drawBorder: false
                                },
                                ticks: {
                                    color: '#94a3b8',
                                    font: { family: 'Inter' },
                                    callback: function(value) {
                                        return activeSymbol + value.toLocaleString();
                                    }
                                }
                            }
                        }
                    }
                });
            }

            // 3. Bar Chart (Top Spending Categories)
            if (barCtx) {
                const barLabels = data.bar.labels;
                const barData = data.bar.data;
                const barBackgrounds = barLabels.map(label => categoryColors[label] || '#a855f7');

                new Chart(barCtx, {
                    type: 'bar',
                    data: {
                        labels: barLabels,
                        datasets: [{
                            data: barData,
                            backgroundColor: barBackgrounds,
                            borderRadius: 6,
                            borderWidth: 0,
                            barThickness: 24
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        indexAxis: 'y', // Horizontal bar chart
                        plugins: {
                            legend: {
                                display: false
                            },
                            tooltip: {
                                callbacks: {
                                    label: function(context) {
                                        return new Intl.NumberFormat('en-US', { style: 'currency', currency: activeCurrency }).format(context.parsed.x);
                                    }
                                }
                            }
                        },
                        scales: {
                            x: {
                                grid: {
                                    color: 'rgba(255, 255, 255, 0.05)',
                                    drawBorder: false
                                },
                                ticks: {
                                    color: '#94a3b8',
                                    font: { family: 'Inter' },
                                    callback: function(value) {
                                        return activeSymbol + value.toLocaleString();
                                    }
                                }
                            },
                            y: {
                                grid: {
                                    display: false
                                },
                                ticks: {
                                    color: '#94a3b8',
                                    font: { family: 'Inter' }
                                }
                            }
                        }
                    }
                });
            }
        })
        .catch(error => console.error('Error fetching dashboard chart data:', error));
});
