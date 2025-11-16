import React, { useEffect, useRef } from "react";
import * as d3 from "d3";

const EMOTIONS = [
  { name: "happy", color: "#FCE205", label: "Alegría" },
  { name: "neutral", color: "#7AD17A", label: "Neutral" },
  { name: "fear", color: "#76C5D7", label: "Miedo" },
  { name: "surprise", color: "#8585E0", label: "Sorpresa" },
  { name: "sad", color: "#4F4F9D", label: "Tristeza" },
  { name: "disgust", color: "#7F2A8C", label: "Asco" },
  { name: "angry", color: "#D13434", label: "Ira" },
];

function PlutchikWheel({ dominantEmotion }) {
  const ref = useRef();

  useEffect(() => {
    const size = 350;
    const radius = size / 2;
    const innerRadius = 30;

    d3.select(ref.current).selectAll("*").remove();
    const svg = d3
      .select(ref.current)
      .attr("width", size)
      .attr("height", size)
      .append("g")
      .attr("transform", `translate(${radius}, ${radius})`);

    const arc = d3
      .arc()
      .innerRadius(innerRadius)
      .outerRadius(radius)
      .padAngle(0.01)
      .cornerRadius(6);

    const pie = d3
      .pie()
      .value(1)
      .sort(null);

    const arcs = svg
      .selectAll("arc")
      .data(pie(EMOTIONS))
      .enter()
      .append("path")
      .attr("d", arc)
      .attr("fill", (d) => d.data.color)
      .attr("opacity", (d) =>
        d.data.name === dominantEmotion ? 1 : 0.25
      )
      .attr("stroke", "#fff")
      .attr("stroke-width", 2)
      .style("transition", "all 0.3s ease")
      .on("mouseover", function () {
        d3.select(this).attr("opacity", 0.9);
      })
      .on("mouseout", function (event, d) {
        d3.select(this).attr(
          "opacity",
          d.data.name === dominantEmotion ? 1 : 0.25
        );
      })
      .append("title")
      .text((d) => d.data.label);

    // Texto central
    svg
      .append("text")
      .attr("text-anchor", "middle")
      .attr("dy", "0.3em")
      .style("font-size", "22px")
      .style("font-weight", "bold")
      .text(
        dominantEmotion
          ? dominantEmotion.toUpperCase()
          : "—"
      );

  }, [dominantEmotion]);

  return (
    <div style={{ textAlign: "center" }}>
      <svg ref={ref}></svg>
    </div>
  );
}

export default PlutchikWheel;
