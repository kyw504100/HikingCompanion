async function sendMessage() {
            const input = document.getElementById("userInput").value;
            const responseDiv = document.getElementById("response");

            //如果input是空白，就show "Please enter a message"，otherwise show "Loading..."
            //********** .innerHTML就是以JavaScript的形式，去print東西上去
            if(!input){
                responseDiv.innerHTML = "Please enter a message.";
            }
            responseDiv.innerHTML = "Loading...";

            try{
                //以下try入面的內容，是直接採用fetch code provided from API provider (copy typescript)

              const response = await fetch("https://openrouter.ai/api/v1/chat/completions", {
                    method: "POST",
                    headers: {
                        //Authorization是輸入你將要用的API Key
                        Authorization: "Bearer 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",

                        //"HTTP-Referer": "<YOUR_SITE_URL>", // Optional. Site URL for rankings on openrouter.ai.
                        //"X-Title": "<YOUR_SITE_NAME>", // Optional. Site title for rankings on openrouter.ai.
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({
                        model: "deepseek/deepseek-r1:free",
                        messages: [
                            {
                                role: "user",
                                content: input
                            },
                        ],
                         
                    }),
                });
                //data是用來展示data是怎樣get的，以json的形式去看入面的格式是怎樣
                const data = await response.json();
                console.log(data);

                //**********創建一個叫"markdownText"的variable用來store AI gen出來的答覆，而想要這個答覆
                // ? 是為了讓你可以safely access to data without error, 如有error，就跳去catch的部分
                // 首先就要將上面fetch的東西，用"response"去store住
                // 之後將"response" json format化，store入"data"
                // 而現在data已是一個json，而AI gen出來的回覆，就在data json入面的"choices"這個只有1 length的Array入面，所以--->data.choices?.[0]?
                //而這個[0]入面的"message"有"content"，回覆就在"content"入面，所以---> markdownText = data.choices?.[0]?.message?.content || "No response received"

                const markdownText = data.choices?.[0]?.message?.content || "No response received.";
                responseDiv.innerHTML = marked.parse(markdownText);

            }catch(error){
                responseDiv.innerHTML = "Error: " + error.message;
            }
        }