import React from 'react'

export const CHOICES = ['A', 'B', 'C', 'D']

export default function Quiz({ questions, answers, onAnswer, onSubmit, busy }) {
  const complete = questions.every((_, index) => Boolean(answers[index]))

  return (
    <form onSubmit={(event) => {
      event.preventDefault()
      if (complete) onSubmit()
    }}>
      <h2>Quiz</h2>
      {questions.map((item, index) => (
        <fieldset key={index} disabled={busy}>
          <legend>{index + 1}. {item.question}</legend>
          {CHOICES.map((letter) => (
            <label className="option" key={letter}>
              <input type="radio" name={`question-${index}`} value={letter}
                checked={answers[index] === letter} onChange={() => onAnswer(index, letter)} />
              <span>{letter}. {item.options[letter]}</span>
            </label>
          ))}
        </fieldset>
      ))}
      <div className="actions">
        <span className="hint">{answers.filter(Boolean).length} of {questions.length} answered</span>
        <button disabled={!complete || busy}>{busy ? 'Grading…' : 'Submit answers'}</button>
      </div>
    </form>
  )
}
