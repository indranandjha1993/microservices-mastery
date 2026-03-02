"""
Chapter 1: Microservices Decision Matrix
Interactive CLI tool that recommends monolith vs microservices based on project characteristics.
"""

from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class Question:
    """A single question in the decision matrix."""
    text: str
    answers: List[Tuple[str, str]]  # (display_text, score_key)


# Scoring system: monolith vs microservices
SCORES = {
    "team_size_small": 1.0,        # Monolith favorable
    "team_size_medium": 0.5,       # Neutral
    "team_size_large": 0.0,        # Microservices favorable

    "scaling_none": 1.0,           # Monolith favorable
    "scaling_some": 0.5,           # Neutral
    "scaling_all": 0.0,            # Microservices favorable

    "deployment_monthly": 1.0,     # Monolith favorable
    "deployment_weekly": 0.5,      # Neutral
    "deployment_daily": 0.0,       # Microservices favorable

    "domain_coupled": 1.0,         # Monolith favorable
    "domain_semi_coupled": 0.5,    # Neutral
    "domain_separate": 0.0,        # Microservices favorable

    "devops_minimal": 1.0,         # Monolith favorable
    "devops_some": 0.5,            # Neutral
    "devops_expert": 0.0,          # Microservices favorable

    "maturity_startup": 1.0,       # Monolith favorable
    "maturity_growing": 0.5,       # Neutral
    "maturity_mature": 0.0,        # Microservices favorable

    "consistency_critical": 1.0,   # Monolith favorable
    "consistency_important": 0.5,  # Neutral
    "consistency_eventual": 0.0,   # Microservices favorable
}


QUESTIONS = [
    Question(
        text="How many developers will work on this project?",
        answers=[
            ("1-10 developers", "team_size_small"),
            ("10-30 developers", "team_size_medium"),
            ("30+ developers", "team_size_large"),
        ]
    ),
    Question(
        text="Do you need to scale different parts of the system independently?",
        answers=[
            ("No, uniform scaling is fine", "scaling_none"),
            ("Maybe - some areas need different scaling", "scaling_some"),
            ("Yes - different components have very different load profiles", "scaling_all"),
        ]
    ),
    Question(
        text="How often do you plan to deploy to production?",
        answers=[
            ("Monthly or less", "deployment_monthly"),
            ("Weekly", "deployment_weekly"),
            ("Multiple times per day", "deployment_daily"),
        ]
    ),
    Question(
        text="How clearly can you define service boundaries in your domain?",
        answers=[
            ("Domain is tightly coupled, hard to separate", "domain_coupled"),
            ("Some areas can be separated, others are intertwined", "domain_semi_coupled"),
            ("Clear business domains with minimal dependencies", "domain_separate"),
        ]
    ),
    Question(
        text="What's your team's DevOps and infrastructure expertise?",
        answers=[
            ("Minimal - we want to focus on code", "devops_minimal"),
            ("Some - we have basic CI/CD but limited container experience", "devops_some"),
            ("Expert - we have strong Kubernetes/Docker experience", "devops_expert"),
        ]
    ),
    Question(
        text="What's your product maturity level?",
        answers=[
            ("Startup/MVP - experimenting with product-market fit", "maturity_startup"),
            ("Growing - scaling with market demand", "maturity_growing"),
            ("Mature - stable product with high traffic", "maturity_mature"),
        ]
    ),
    Question(
        text="How critical is data consistency across your application?",
        answers=[
            ("Critical - must maintain ACID properties", "consistency_critical"),
            ("Important - some eventual consistency acceptable", "consistency_important"),
            ("Not critical - eventual consistency is fine", "consistency_eventual"),
        ]
    ),
]


def print_banner():
    """Print welcome banner."""
    print("\n" + "="*70)
    print("  MICROSERVICES vs MONOLITH DECISION MATRIX")
    print("  Chapter 1: Why Microservices?")
    print("="*70 + "\n")
    print("Answer the following questions to get a recommendation on which")
    print("architecture style is better suited for your project.\n")


def print_question(question_num: int, question: Question):
    """Print a question with answer options."""
    print(f"\nQuestion {question_num}/{len(QUESTIONS)}")
    print(f"{question.text}\n")
    for i, (text, _) in enumerate(question.answers, 1):
        print(f"  {i}. {text}")


def get_answer(question: Question) -> str:
    """Get user's answer to a question."""
    while True:
        try:
            choice = int(input("\nYour answer (enter number): "))
            if 1 <= choice <= len(question.answers):
                return question.answers[choice - 1][1]
            print(f"Please enter a number between 1 and {len(question.answers)}")
        except ValueError:
            print("Please enter a valid number")


def calculate_score(answers: List[str]) -> float:
    """
    Calculate microservices score (0-1).
    0 = Monolith strongly recommended
    1 = Microservices strongly recommended
    0.5 = Either architecture could work
    """
    total = sum(SCORES[answer] for answer in answers)
    return total / len(answers)


def print_recommendation(score: float):
    """Print architecture recommendation based on score."""
    print("\n" + "="*70)
    print("RECOMMENDATION")
    print("="*70 + "\n")

    if score < 0.3:
        arch = "MONOLITH"
        icon = "🎯"
        explanation = """
Your project characteristics strongly favor a monolithic architecture:

✓ Smaller team that can work effectively on a single codebase
✓ Uniform scaling needs across the application
✓ Less frequent deployment requirements
✓ Tight domain coupling that's hard to separate
✓ Data consistency is important
✓ Limited DevOps infrastructure expertise

RECOMMENDATIONS:
- Start with a well-structured FastAPI or Django monolith
- Use clear separation of concerns with layered architecture
- Plan for database optimization and caching
- Implement comprehensive logging and monitoring from day one
- Document domain boundaries clearly for potential future refactoring
- Build the monolith as if you'll eventually extract services

WATCH OUT FOR:
- Don't let the monolith become a "big ball of mud"
- As your team grows, you may need to revisit this decision
- Keep domain boundaries clear even within the monolith
        """

    elif score < 0.7:
        arch = "HYBRID / GRADUAL MIGRATION"
        icon = "⚖️"
        explanation = """
Your project characteristics could work with either architecture:

RECOMMENDED APPROACH: Start with a monolith, extract services as needed

This is the most common and safest approach:
✓ Faster initial delivery with monolithic architecture
✓ Clear domain boundaries make services easy to extract later
✓ Avoid premature complexity of full microservices
✓ Extract services when you have specific scaling needs

WHEN TO EXTRACT SERVICES:
- When you have 15+ developers and coordination becomes difficult
- When specific components need independent scaling
- When deployment frequency demands it
- When you understand the domain boundaries well enough

START HERE:
- Build as a modular monolith with clear service boundaries
- Use an event bus internally for loose coupling
- Containerize the monolith (Docker)
- Plan your first service extraction based on scaling needs
        """

    else:
        arch = "MICROSERVICES"
        icon = "🚀"
        explanation = """
Your project characteristics strongly favor a microservices architecture:

✓ Large team that needs to work independently
✓ Components with different scaling requirements
✓ High deployment frequency and velocity needed
✓ Clear, separable domain boundaries
✓ Strong DevOps and containerization expertise
✓ Eventual consistency is acceptable

CRITICAL SUCCESS FACTORS:
- Invest heavily in infrastructure and observability
- Establish clear APIs and contracts between services
- Implement distributed tracing and logging
- Plan for service discovery and load balancing
- Have a rollback and deployment strategy

AVOID THESE PITFALLS:
- Don't start with microservices for unvalidated products
- Don't create too many services (start with 3-5)
- Don't neglect operational complexity
- Don't skip observability and monitoring
- Don't ignore network latency and failures

RECOMMENDED TECH STACK:
- API Framework: FastAPI or Django REST Framework
- Orchestration: Kubernetes or AWS ECS
- Service Discovery: Consul, Eureka, or Kubernetes DNS
- Message Queue: Kafka, RabbitMQ, or managed services
- Monitoring: Prometheus + Grafana, ELK, or cloud providers
        """

    print(f"{icon} RECOMMENDED ARCHITECTURE: {arch}")
    print(explanation)
    print("="*70 + "\n")

    # Print score breakdown
    print("SCORE BREAKDOWN:")
    print(f"  Monolith Favorable: {(1.0 - score):.1%}")
    print(f"  Microservices Favorable: {score:.1%}\n")


def run_assessment():
    """Run the full assessment."""
    print_banner()

    answers = []
    for i, question in enumerate(QUESTIONS, 1):
        print_question(i, question)
        answer = get_answer(question)
        answers.append(answer)
        print(f"✓ Selected: {next(text for text, key in question.answers if key == answer)}")

    # Calculate and display recommendation
    score = calculate_score(answers)
    print_recommendation(score)

    # Offer to print detailed scores
    print("\nDETAILED QUESTION SCORES (0=Monolith, 1=Microservices):")
    for i, (question, answer) in enumerate(zip(QUESTIONS, answers), 1):
        score_value = SCORES[answer]
        selected_text = next(text for text, key in question.answers if key == answer)
        bar_length = int(score_value * 20)
        bar = "█" * bar_length + "░" * (20 - bar_length)
        print(f"  Q{i}: [{bar}] {score_value:.1f} - {selected_text}")


if __name__ == "__main__":
    try:
        run_assessment()
    except KeyboardInterrupt:
        print("\n\nAssessment cancelled.")
