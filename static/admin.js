function addNewCardToUI() {
    const container = document.getElementById('cards-container');
    const template = document.getElementById('new-card-template');
    
    if (!template || !container) return;
    
    const clone = template.content.cloneNode(true);
    container.appendChild(clone);
}

function getCardData(card) {
    const data = {};
    const id = card.getAttribute('data-id');
    if (id) data.id = parseInt(id);

    const inputs = card.querySelectorAll('input');
    inputs.forEach(input => {
        if (input.name) data[input.name] = input.value;
    });
    return data;
}

async function saveAll() {
    const cards = document.querySelectorAll('.class-card');
    const allData = [];

    cards.forEach(card => {
        const cardData = getCardData(card);
        if (cardData.name && cardData.name.trim() !== "") {
            allData.push(cardData);
        }
    });

    if (allData.length === 0) return;

    try {
        const response = await fetch('/save_all_classes', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(allData)
        });

        if (response.ok) {
            location.reload();
        } else {
            alert('Ошибка сохранения');
        }
    } catch (error) {
        console.error(error);
    }
}

async function deleteClass(id) {
    if (!confirm('Удалить класс?')) return;

    try {
        const response = await fetch(`/delete_class/${id}`, { method: 'DELETE' });
        if (response.ok) {
            document.getElementById(`card-${id}`).remove();
        }
    } catch (error) {
        console.error(error);
    }
}

async function saveAll() {
    const cards = document.querySelectorAll('.class-card');
    const allData = [];
    const siteTitle = document.getElementById('site-title-input').value;

    cards.forEach(card => {
        const cardData = getCardData(card);
        if (cardData.name && cardData.name.trim() !== "") {
            allData.push(cardData);
        }
    });

    try {
        // 1. Сохраняем заголовок
        await fetch('/save_settings', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title: siteTitle })
        });

        // 2. Сохраняем классы
        if (allData.length > 0) {
            const response = await fetch('/save_all_classes', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(allData)
            });
            if (response.ok) {
                alert('Все изменения сохранены!');
                location.reload();
            }
        } else {
            alert('Заголовок обновлен!');
            location.reload();
        }
    } catch (e) {
        alert('Ошибка сохранения');
    }
}