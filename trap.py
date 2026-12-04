import matplotlib.pyplot as plt


class Solution:
    def trapping(self, heights):
        n = len(heights)
        arrl = [0] * n   # max height to the left of each bar
        arrr = [0] * n   # max height to the right of each bar

        mx = 0
        for i in range(n):
            arrl[i] = mx
            mx = max(heights[i], mx)

        mx = 0
        for i in range(n - 1, -1, -1):
            arrr[i] = mx
            mx = max(heights[i], mx)

        total = 0
        water = [0] * n  # water stored above each bar (used for the graph)
        for i in range(n):
            w = min(arrl[i], arrr[i]) - heights[i]
            if w > 0:
                water[i] = w
                total += w
        return total, water


def plot_trapped_water(heights, water, total):
    x = range(len(heights))
    fig, ax = plt.subplots(figsize=(10, 5))

    # Bars (the elevation map)
    ax.bar(x, heights, color="#6b6b6b", edgecolor="black", width=1.0, label="Bars")
    # Water stacked on top of the bars
    ax.bar(x, water, bottom=heights, color="#FFC0CB", edgecolor="black",
           width=1.0, alpha=0.8, label="Trapped water")

    # Show water units inside each water block
    for i, w in enumerate(water):
        if w > 0:
            ax.text(i, heights[i] + w / 2, str(w), ha="center", va="center",
                    color="white", fontsize=9, fontweight="bold")

    ax.set_title(f"Trapping Rain Water  |  Total trapped = {total} units")
    ax.set_xlabel("Index")
    ax.set_ylabel("Height")
    ax.set_xticks(list(x))
    ax.legend()
    plt.tight_layout()
    plt.savefig("trapping_rain_water.png", dpi=150)
    plt.show()


if __name__ == "__main__":
    heights = [4, 2, 0, 3, 2, 5]
    total, water = Solution().trapping(heights)
    print("Heights:", heights)
    print("Water per index:", water)
    print("Total trapped water:", total)
    plot_trapped_water(heights, water, total)
