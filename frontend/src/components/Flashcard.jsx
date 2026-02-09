import { useState } from 'react';

const Flashcard = ({ question, answer }) => {
    const [isFlipped, setIsFlipped] = useState(false);

    const handleClick = () => {
        setIsFlipped(!isFlipped);
    };

    return (
        <div className={`flashcard-container ${isFlipped ? 'flipped' : ''}`} onClick={handleClick}>
            <div className="flashcard-inner">
                <div className="flashcard-front">
                    <div className="flashcard-content">
                        <span className="flashcard-label">Question</span>
                        <p>{question}</p>
                    </div>
                    <div className="flashcard-instruction">Click to flip</div>
                </div>
                <div className="flashcard-back">
                    <div className="flashcard-content">
                        <span className="flashcard-label">Answer</span>
                        <p>{answer}</p>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Flashcard;
