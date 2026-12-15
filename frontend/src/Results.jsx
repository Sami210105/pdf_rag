import React from 'react'

export default function Results({ questions, grade }) {
  return (
    <section aria-labelledby="results-heading">
      <h2 id="results-heading" tabIndex={-1} ref={(node) => node?.focus()}>Results</h2>
      <p className="score">{grade.score}/{grade.total} <span>– {grade.percentage}%</span></p>
      <ol className="review">
        {grade.results.map((result, index) => {
          const item = questions[index]
          return (
            <li className={result.is_correct ? 'correct' : 'incorrect'} key={index}>
              <strong>{item.question}</strong>
              <p>{result.is_correct ? 'Correct' : 'Incorrect'} · You selected {result.selected}. {item.options[result.selected]}</p>
              <p>Correct answer: {result.correct}. {item.options[result.correct]}</p>
            </li>
          )
        })}
      </ol>
    </section>
  )
}
