const API_URL = "/api/polls/";

function cardParts(poll) {
  return [
    poll.title,
    poll.choices.map((choice) => choice.text).join(", "),
    `Ovozlar: ${poll.votes_count}, ${poll.is_open ? "ochiq" : "yopilgan"}`,
  ];
}

