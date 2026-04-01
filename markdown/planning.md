Project Scope:

# Project

Build a mock exam generator for students in high school. The product should generate a mock exam based on a dataset of pre-generated questions.

## Part 1: Dataset creation

Generate a dataset with questions that could be relevant for a mock exam. You can use an LLM to generate this dataset.

## Part 2: Mock exam generation

In a UI, the user should be able to describe the mock exam that they want to get in natural language. Retrieve the most fitting questions and visualize them in a UI.

Example queries:

- I am in grade 7 in Germany and will write an exam about photosynthesis tomorrow. Create a mock exam for me.
- Geometry, but no questions about circles.

## Bonus: Grading

Let the student upload their answers and grade them.

**General guidance**

- The project should consist of three parts: (1) a dataset creation pipeline, (2) a backend, and (3) a frontend.
- Free to choose any technology that you want.
- Important: Think about this project like a Product Engineer. Make thoughts about what this product would need for you to use it in school. Feel free to change/challenge requirements and to add extra features based on your product intuition.


Feature Discussion:
* Ask whether student or teacher is creating the exam:
- if teacher then rely on bank of notes etc taught to that class (is there a way to game this as a student)
- if student then potentially ask class & high school. If there are shared notes from other students in the grade then use that as the curriculum for creating the test
* Then based on the specific query we further prune the questions to tailor based on the query.
* Also ask what kind of exam they are prepping for -> school end of year exams, GCSE, A-Level (can ask country too), improve my knowledge
* Upon completion:
- Grade strong and weak areas
- If weak areas -> follow up prompt, do you want to try a second test and focus on this area
- Can also ask, other students in your school are studying these subjects (try mock exam there)
- Basically some kind of motivator or prompt to get them to keep using the product beyond the first Exam
- Upload/Google Drive for content (ignore this because we are relying on dataset)
- Practice vs Exam Mode -> hints & untimed vs no-hints and strict timing

* Visual style and question style
-> If possible match the type of exam being taken as closely as possible. 
-> We can create visual style for a single type of exam eg A-Levels.


Technical Features:
- Need to not see the same question twice in a short amount of time?


-Final Features (product):
* Ask grade and schooling system even if no mention of it in the query (or we need to add as fields to fill out)
* First filter to level and subject
* Then take into account specific nuances based on incoming query
* Post exam analysis & motivator for next exam (making the user want to try again)



